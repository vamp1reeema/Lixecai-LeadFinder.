import html

async def send_status(
    session, token, chat_id, source_count, checked, leads, errors,
    test_mode=False, matches=0
):
    mode = "🧪 ТЕСТОВЫЙ ПРОГОН" if test_mode else "🟢 Обычное сканирование"
    text = (
        f"{mode}\n"
        "🟢 <b>Lixecai LeadFinder: сканирование завершено</b>\n"
        f"Источников в настройках: <b>{source_count}</b>\n"
        f"Постов проверено: <b>{checked}</b>\n"
        f"Совпадений по ключевым словам: <b>{matches}</b>\n"
        + (f"Подходящих заявок найдено (без отправки): <b>{leads}</b>\n" if test_mode
           else f"Заявок отправлено: <b>{leads}</b>\n")
        + f"Ошибок источников/отправки: <b>{errors}</b>\n"
        + ("Тестовый режим не отправляет заявки и не меняет базу обработанных постов.\n" if test_mode else "")

    )
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    async with session.post(url, json={
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }) as response:
        result = await response.json()
        if response.status != 200 or not result.get("ok"):
            raise RuntimeError(f"Telegram Bot API error: {result}")


async def send_lead(session, token, chat_id, source, message_id, text, keyword, risk_labels=None):
    excerpt = text[:1200] + ("…" if len(text) > 1200 else "")
    link = f"https://t.me/{source}/{message_id}"
    lines = [
        "🔎 <b>Найдено сообщение с потенциальной заявкой</b>",
        f"💬 <b>Публичный источник:</b> {html.escape(source)}",
        f"🎯 <b>Совпадение:</b> {html.escape(keyword)}",
    ]
    if risk_labels:
        lines.append("")
        lines.append("<b>На что обратить внимание:</b>")
        lines.extend(html.escape(label) for label in risk_labels)
    lines.extend([
        "",
        html.escape(excerpt),
        "",
        f'<a href="{link}">Открыть сообщение</a>'
    ])
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    async with session.post(url, json={
        "chat_id": chat_id,
        "text": "\n".join(lines),
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }) as response:
        result = await response.json()
        if response.status != 200 or not result.get("ok"):
            raise RuntimeError(f"Telegram Bot API error: {result}")



async def send_hourly_status(
    session, token, chat_id, source_count, hour_start,
    checked, matches, leads, errors
):
    from datetime import datetime, timedelta, timezone

    utc_start = datetime.strptime(
        hour_start, "%Y-%m-%dT%H:00:00Z"
    ).replace(tzinfo=timezone.utc)
    samara_tz = timezone(timedelta(hours=4))
    start = utc_start.astimezone(samara_tz)
    end = (utc_start + timedelta(hours=1)).astimezone(samara_tz)
    period = f"{start:%H:%M}–{end:%H:%M} (Самара, UTC+4)"
    text = (
        "🟢 Обычное сканирование\n"
        "🟢 <b>Lixecai LeadFinder час завершен</b>\n"
        f"Период: <b>{period}</b>\n"
        f"Источников в настройках: <b>{source_count}</b>\n"
        f"Постов проверено: <b>{checked}</b>\n"
        f"Совпадений по ключевым словам: <b>{matches}</b>\n"
        f"Потенциальных заявок отправлено: <b>{leads}</b>\n"
        f"Ошибок источников/отправки: <b>{errors}</b>"
    )
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    async with session.post(url, json={
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }) as response:
        result = await response.json()
        if response.status != 200 or not result.get("ok"):
            raise RuntimeError(f"Telegram Bot API error: {result}")


async def send_external_lead(
    session, token, chat_id, source, link, text, keyword, risk_labels=None
):
    excerpt = text[:1200] + ("…" if len(text) > 1200 else "")
    lines = [
        "🔎 <b>Найдена потенциальная заявка</b>",
        f"💬 <b>Источник:</b> {html.escape(source)}",
        f"🎯 <b>Совпадение:</b> {html.escape(keyword)}",
    ]
    if risk_labels:
        lines.extend(["", "<b>На что обратить внимание:</b>"])
        lines.extend(html.escape(label) for label in risk_labels)
    lines.extend([
        "",
        html.escape(excerpt),
        "",
        f'<a href="{html.escape(link, quote=True)}">Открыть проект</a>'
    ])
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    async with session.post(url, json={
        "chat_id": chat_id,
        "text": "\n".join(lines),
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }) as response:
        result = await response.json()
        if response.status != 200 or not result.get("ok"):
            raise RuntimeError(f"Telegram Bot API error: {result}")
