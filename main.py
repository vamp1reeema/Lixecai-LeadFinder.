import asyncio
import logging
import os
import re
import aiohttp
from bs4 import BeautifulSoup

from config import BOT_TOKEN, BOT_CHAT_ID, SETTINGS
from database import connect, get_last_id, set_last_id, add_hourly_stats
from dedup import content_fingerprint, ensure_content_dedup_table, remember_sent_content, was_content_sent
from filters import classify_lead_risks, find_keyword, lead_rejection_reason
from notifier import send_lead, send_external_lead
from flru_source import fetch_flru_projects

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
SOURCE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{4,31}$")


def extract_messages(page_html, source):
    """Extract posts from Telegram's public web preview."""
    soup = BeautifulSoup(page_html, "html.parser")
    found = []
    for item in soup.select("[data-post]"):
        post = item.get("data-post", "")
        match = re.fullmatch(re.escape(source) + r"/(\d+)", post)
        if not match:
            continue
        text_node = item.select_one(".tgme_widget_message_text")
        message_text = text_node.get_text(" ", strip=True) if text_node else ""
        found.append((int(match.group(1)), message_text))

    unique = {}
    for message_id, message_text in found:
        if message_id not in unique or (not unique[message_id] and message_text):
            unique[message_id] = message_text
    return sorted(unique.items(), key=lambda x: x[0])


async def fetch_source_messages(http, source, limit, last_id=0):
    """Fetch new posts, paging backwards until the saved cursor is reached.

    On a first scan (last_id=0), keep the bounded initial window. On later
    scans, do not cap the backlog: continue paging until the previous cursor
    is present, so a busy channel or missed scheduled run cannot create a gap.
    """
    collected = {}
    before = None
    page_number = 0
    initial_page_count = max(1, min(5, (limit + 19) // 20 + 1))

    while True:
        url = f"https://t.me/s/{source}"
        if before is not None:
            url += f"?before={before}"

        async with http.get(url, allow_redirects=True) as response:
            content_type = response.headers.get("Content-Type", "unknown")
            final_url = str(response.url)
            redirect_chain = [
                f"{item.status} -> {item.url}" for item in response.history
            ]
            if response.status != 200:
                raise RuntimeError(
                    f"HTTP {response.status} при чтении {source}; "
                    f"final_url={final_url}; redirects={redirect_chain}"
                )
            page = await response.text()

        if page_number == 0:
            log_page_diagnostics(
                page, source, content_type, final_url, redirect_chain
            )

        page_messages = extract_messages(page, source)
        if not page_messages:
            break

        previous_count = len(collected)
        for message_id, message_text in page_messages:
            if message_id not in collected or (not collected[message_id] and message_text):
                collected[message_id] = message_text

        oldest_id = min(message_id for message_id, _ in page_messages)
        if len(collected) == previous_count or oldest_id <= 1:
            break

        # A known cursor means we must keep paging until we reach it.
        if last_id and oldest_id <= last_id:
            break

        # First-time setup intentionally reads only the latest window.
        if not last_id and len(collected) >= limit:
            break

        before = oldest_id
        page_number += 1

    messages = sorted(collected.items(), key=lambda item: item[0])
    if last_id:
        return [item for item in messages if item[0] > last_id]
    return messages[-limit:]


def log_page_diagnostics(page, source, content_type, final_url, redirect_chain):
    soup = BeautifulSoup(page, "html.parser")
    title_node = soup.title
    title = title_node.get_text(" ", strip=True) if title_node else "(no title)"
    data_posts = soup.select("[data-post]")
    wrappers = soup.select(".tgme_widget_message_wrap")
    message_nodes = soup.select(".tgme_widget_message")
    text_nodes = soup.select(".tgme_widget_message_text")
    lowered = page.lower()
    markers = [
        marker for marker in ("captcha", "too many requests", "unavailable",
                              "not found", "unsupported", "cloudflare")
        if marker in lowered
    ]
    final_path = response_path = final_url.split("?", 1)[0].rstrip("/")
    expected_path = f"https://t.me/s/{source}"
    if final_path == expected_path:
        page_kind = "telegram_preview_path"
    elif final_path.rstrip("/").endswith("/" + source):
        page_kind = "channel_landing_or_redirect"
    else:
        page_kind = "unexpected_redirect_or_page"

    logging.info(
        "Диагностика %s: content-type=%s, bytes=%s, requested=%s, final_url=%s, "
        "redirects=%s, page_kind=%s, title=%r, data-post=%s, message_nodes=%s, "
        "wrappers=%s, text_nodes=%s, markers=%s",
        source, content_type, len(page.encode("utf-8")),
        expected_path, final_url, redirect_chain or "none", page_kind, title[:160],
        len(data_posts), len(message_nodes), len(wrappers), len(text_nodes),
        markers or "none"
    )
    if not data_posts:
        excerpt = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))[:350]
        logging.info("Фрагмент ответа %s: %r", source, excerpt or page[:350])


async def scan_source(http, conn, source, test_mode=False, seen_content=None):
    stats = {"checked": 0, "leads": 0, "errors": 0, "matches": 0}
    if seen_content is None:
        seen_content = set()
    if not isinstance(source, str) or not SOURCE_RE.fullmatch(source):
        logging.warning("Пропущен некорректный username источника: %r", source)
        stats["errors"] += 1
        return stats

    limit = max(1, int(SETTINGS.get("scan_limit_per_source", 40)))
    try:
        last_id = get_last_id(conn, source)
        messages = await fetch_source_messages(
            http, source, limit, 0 if test_mode else last_id
        )
    except Exception:
        logging.exception("Не удалось получить публикации источника %s", source)
        stats["errors"] += 1
        return stats
    if not messages:
        # No new posts since the saved cursor is a normal idle state, not an error.
        logging.info("Для %s новых публикаций нет", source)
        return stats

    logging.info(
        "Источник %s: извлечено постов=%s, текстовых=%s",
        source, len(messages), sum(bool(text.strip()) for _, text in messages)
    )
    last_id = get_last_id(conn, source)
    if test_mode:
        # Test mode deliberately re-checks the latest posts and never changes
        # the saved cursor, so the normal scanner's state remains untouched.
        selected_messages = messages[-limit:]
        logging.info("ТЕСТ: %s — повторно проверяем последние %s постов без изменения базы",
                     source, len(selected_messages))
    else:
        selected_messages = messages
        logging.info("Источник %s: новых постов для проверки: %s",
                     source, len(selected_messages))

    stats["checked"] = len(selected_messages)
    for message_id, message_text in selected_messages:
        keyword = find_keyword(message_text, SETTINGS.get("keywords", []))
        rejection_reason = lead_rejection_reason(
            message_text,
            SETTINGS.get("ignore_words", [])
        )
        is_spam = rejection_reason is not None
        if keyword:
            stats["matches"] += 1
            logging.info(
                "%s Совпадение: %s/%s keyword=%r spam=%s text=%r",
                "ТЕСТ:" if test_mode else "",
                source, message_id, keyword, rejection_reason or "пропущено фильтром", message_text[:240]
            )
        if keyword and not is_spam:
            fingerprint = content_fingerprint(message_text)
            already_seen_this_run = fingerprint in seen_content
            already_sent = not test_mode and was_content_sent(conn, message_text)
            if already_seen_this_run or already_sent:
                logging.info(
                    "%s Дубль пропущен: %s/%s — точный текст уже встречался/отправлялся",
                    "ТЕСТ:" if test_mode else "",
                    source, message_id,
                )
            elif test_mode:
                # Dry-run deduplicates within this run but never changes persistent state.
                seen_content.add(fingerprint)
                stats["leads"] += 1
                logging.info(
                    "ТЕСТ: подходящая заявка (НЕ ОТПРАВЛЯЮ): %s/%s keyword=%r text=%r",
                    source, message_id, keyword, message_text[:500]
                )
            else:
                try:
                    await send_lead(
                        http, BOT_TOKEN, BOT_CHAT_ID, source, message_id, message_text, keyword,
                        risk_labels=classify_lead_risks(message_text)
                    )
                    remember_sent_content(conn, message_text, source, message_id)
                    seen_content.add(fingerprint)
                    stats["leads"] += 1
                    logging.info("Уведомление отправлено: %s/%s", source, message_id)
                except Exception:
                    stats["errors"] += 1
                    logging.exception("Не удалось отправить уведомление; остановка источника")
                    return stats

        if not test_mode:
            set_last_id(conn, source, message_id)
    return stats


async def scan_flru(http, conn, test_mode=False, seen_content=None):
    """Scan public RSS; only projects explicitly marked 'для всех' are eligible."""
    stats = {"checked": 0, "leads": 0, "errors": 0, "matches": 0}
    if seen_content is None:
        seen_content = set()
    try:
        projects = await fetch_flru_projects(http)
    except Exception:
        logging.exception("Не удалось получить RSS FL.ru")
        stats["errors"] += 1
        return stats

    limit = max(1, int(SETTINGS.get("scan_limit_per_source", 40)))
    projects = projects[:limit]
    stats["checked"] = len(projects)
    for project in reversed(projects):
        title = project["title"]
        if "для всех" not in title.lower():
            continue
        text = (title + " " + project["description"]).strip()
        keyword = find_keyword(text, SETTINGS.get("keywords", []))
        if not keyword:
            continue
        stats["matches"] += 1
        if lead_rejection_reason(text, SETTINGS.get("ignore_words", [])):
            continue
        fingerprint = content_fingerprint(text)
        if fingerprint in seen_content or (not test_mode and was_content_sent(conn, text)):
            continue
        if test_mode:
            seen_content.add(fingerprint)
            stats["leads"] += 1
            logging.info("ТЕСТ FL.ru: подходящий бесплатный проект: %r %s", title, project["url"])
            continue
        try:
            await send_external_lead(
                http, BOT_TOKEN, BOT_CHAT_ID, "FL.ru", project["url"],
                text, keyword, risk_labels=classify_lead_risks(text)
            )
            remember_sent_content(conn, text, "FL.ru", project["project_id"])
            seen_content.add(fingerprint)
            stats["leads"] += 1
            logging.info("Уведомление FL.ru отправлено: %s", project["url"])
        except Exception:
            stats["errors"] += 1
            logging.exception("Не удалось отправить заявку FL.ru")
            break
    return stats


async def scan_public_rss(http, conn, test_mode=False, seen_content=None):
    """Scan public freelance RSS feeds without account/API credentials."""
    from rss_sources import fetch_public_rss_projects

    stats = {"checked": 0, "leads": 0, "errors": 0, "matches": 0}
    if seen_content is None:
        seen_content = set()
    try:
        projects = await fetch_public_rss_projects(http)
    except Exception:
        logging.exception("Не удалось получить публичные RSS-ленты")
        stats["errors"] += 1
        return stats

    limit = max(1, int(SETTINGS.get("scan_limit_per_source", 40)))
    for project in projects[:limit * 2]:
        stats["checked"] += 1
        text = (project["title"] + " " + project["description"]).strip()
        keyword = find_keyword(text, SETTINGS.get("keywords", []))
        if not keyword:
            continue
        stats["matches"] += 1
        if lead_rejection_reason(text, SETTINGS.get("ignore_words", [])):
            continue
        fingerprint = content_fingerprint(text)
        if fingerprint in seen_content or (not test_mode and was_content_sent(conn, text)):
            continue
        if test_mode:
            seen_content.add(fingerprint)
            stats["leads"] += 1
            logging.info("ТЕСТ %s: подходящий проект %r %s",
                         project["source"], project["title"], project["url"])
            continue
        try:
            await send_external_lead(
                http, BOT_TOKEN, BOT_CHAT_ID, project["source"],
                project["url"], text, keyword,
                risk_labels=classify_lead_risks(text)
            )
            remember_sent_content(
                conn, text, project["source"], project["project_id"]
            )
            seen_content.add(fingerprint)
            stats["leads"] += 1
            logging.info("Уведомление %s отправлено: %s",
                         project["source"], project["url"])
        except Exception:
            stats["errors"] += 1
            logging.exception("Не удалось отправить заявку %s", project["source"])
            break
    return stats


async def run():
    test_mode = os.getenv("TEST_MODE", "").strip().lower() in ("1", "true", "yes", "on")
    conn = connect()
    ensure_content_dedup_table(conn)
    timeout = aiohttp.ClientTimeout(total=30)
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Linux; Android 15) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/130.0.0.0 Mobile Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9,ru;q=0.8"
    }
    try:
        async with aiohttp.ClientSession(timeout=timeout, headers=headers) as http:
            sources = SETTINGS.get("public_sources", [])
            logging.info("Публичных источников в списке: %s", len(sources))
            logging.info("РЕЖИМ: %s", "ТЕСТОВЫЙ (база не изменяется)" if test_mode else "ОБЫЧНЫЙ")
            total = {"checked": 0, "leads": 0, "errors": 0, "matches": 0}
            seen_content = set()
            for source in sources:
                try:
                    result = await scan_source(
                        http, conn, source, test_mode=test_mode, seen_content=seen_content
                    )
                    for key in total:
                        total[key] += result[key]
                except Exception:
                    total["errors"] += 1
                    logging.exception("Ошибка при проверке источника %s", source)

            try:
                flru_result = await scan_flru(
                    http, conn, test_mode=test_mode, seen_content=seen_content
                )
                for key in total:
                    total[key] += flru_result[key]
            except Exception:
                total["errors"] += 1
                logging.exception("Ошибка при проверке FL.ru")

            try:
                rss_result = await scan_public_rss(
                    http, conn, test_mode=test_mode, seen_content=seen_content
                )
                for key in total:
                    total[key] += rss_result[key]
            except Exception:
                total["errors"] += 1
                logging.exception("Ошибка при проверке дополнительных RSS-источников")

            lead_count_label = (
                "подходящих заявок (без отправки)" if test_mode
                else "уведомлений отправлено"
            )
            logging.info(
                "Итог сканирования: проверено=%s, совпадений по ключам=%s, "
                "%s=%s, ошибок=%s",
                total["checked"], total["matches"], lead_count_label,
                total["leads"], total["errors"]
            )
            if not test_mode:
                add_hourly_stats(
                    conn, total["checked"], total["matches"],
                    total["leads"], total["errors"]
                )
    finally:
        conn.close()


if __name__ == "__main__":
    asyncio.run(run())
