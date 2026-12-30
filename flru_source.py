"""Public FL.ru RSS reader."""
import re
import xml.etree.ElementTree as ET

FEED_URL = "https://www.fl.ru/rss/all.xml"


async def fetch_flru_projects(session):
    async with session.get(FEED_URL, allow_redirects=True) as response:
        if response.status != 200:
            raise RuntimeError(f"FL.ru RSS HTTP {response.status}")
        raw = await response.text()
    root = ET.fromstring(raw)
    channel = root.find("channel")
    if channel is None:
        raise RuntimeError("FL.ru RSS: channel element not found")
    projects = []
    for item in channel.findall("item"):
        title = (item.findtext("title") or "").strip()
        description = (item.findtext("description") or "").strip()
        link = (item.findtext("link") or "").strip()
        match = re.search(r"/projects/([0-9]+)", link)
        if not title or not link or not match:
            continue
        projects.append({
            "project_id": int(match.group(1)),
            "title": title,
            "description": description,
            "url": link,
        })
    return projects
