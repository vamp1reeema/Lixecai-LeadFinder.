import asyncio
from datetime import datetime, timedelta, timezone

import aiohttp

from config import BOT_TOKEN, BOT_CHAT_ID, SETTINGS
from database import connect, get_hourly_stats, clear_hourly_stats
from notifier import send_hourly_status


async def run():
    now = datetime.now(timezone.utc)
    previous_hour = (now.replace(
        minute=0, second=0, microsecond=0
    ) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:00:00Z")

    conn = connect()
    try:
        stats = get_hourly_stats(conn, previous_hour)
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as http:
            await send_hourly_status(
                http, BOT_TOKEN, BOT_CHAT_ID, len(SETTINGS.get("public_sources", [])),
                previous_hour, stats["checked"], stats["matches"],
                stats["leads"], stats["errors"]
            )
        # Clear only after Telegram confirms successful delivery.
        clear_hourly_stats(conn, previous_hour)
    finally:
        conn.close()


if __name__ == "__main__":
    asyncio.run(run())
