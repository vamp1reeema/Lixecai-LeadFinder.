"""Public RSS sources for freelance projects."""
import re
import xml.etree.ElementTree as ET

FEEDS = (
    ("Freelancehunt", "https://freelancehunt.com/projects.rss"),
    ("eTXT", "https://www.etxt.ru/rss/tasks/"),
)


async def fetch_public_rss_projects(session):
    projects = []
    for source, url in FEEDS:
        try:
            async with session.get(url, allow_redirects=True) as response:
                if response.status != 200:
                    raise RuntimeError(f"HTTP {response.status}")
                raw = await response.text()
            root = ET.fromstring(raw)
            for item in root.findall(".//item"):
                title = (item.findtext("title") or "").strip()
                description = (item.findtext("description") or "").strip()
                link = (item.findtext("link") or "").strip()
                if not title or not link:
                    continue
                match = re.search(r"(?:projects|tasks|work|order)[/=]([0-9]+)", link)
                project_id = int(match.group(1)) if match else abs(hash(link)) % 2_000_000_000
                projects.append({
                    "source": source,
                    "project_id": project_id,
                    "title": title,
                    "description": description,
                    "url": link,
                })
            logging = __import__("logging").getLogger(__name__)
            logging.info("%s RSS: загружено записей=%s", source, len(root.findall(".//item")))
        except Exception:
            import logging
            logging.exception("Не удалось прочитать RSS %s (%s)", source, url)
    return projects
