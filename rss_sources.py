"""Public RSS sources for freelance projects."""
import hashlib
import logging
import re
import xml.etree.ElementTree as ET

FEEDS = (
    ("Freelancehunt", "https://freelancehunt.com/projects.rss"),
    ("eTXT", "https://www.etxt.ru/rss/tasks/"),
    ("Freelancer.com", "https://www.freelancer.com/rss.xml"),
    ("WordPress Jobs", "https://jobs.wordpress.net/feed/"),
    ("Codeur.com", "https://www.codeur.com/projects?format=rss"),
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
                project_id = int(match.group(1)) if match else int.from_bytes(hashlib.sha256(link.encode("utf-8")).digest()[:4], "big")
                projects.append({
                    "source": source,
                    "project_id": project_id,
                    "title": title,
                    "description": description,
                    "url": link,
                })
            logging.info("%s RSS: загружено записей=%s", source, len(root.findall(".//item")))
        except Exception:
            logging.exception("Не удалось прочитать RSS %s (%s)", source, url)
    return projects
