import sqlite3
from datetime import datetime, timezone
from config import DB_PATH

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS source_state (
        source TEXT PRIMARY KEY,
        last_message_id INTEGER NOT NULL DEFAULT 0
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS app_state (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS hourly_stats (
        hour_start TEXT PRIMARY KEY,
        checked INTEGER NOT NULL DEFAULT 0,
        matches INTEGER NOT NULL DEFAULT 0,
        leads INTEGER NOT NULL DEFAULT 0,
        errors INTEGER NOT NULL DEFAULT 0
    )""")
    conn.commit()
    return conn

def get_last_id(conn, source):
    row = conn.execute(
        "SELECT last_message_id FROM source_state WHERE source = ?", (source,)
    ).fetchone()
    return row[0] if row else 0

def set_last_id(conn, source, message_id):
    conn.execute("""INSERT INTO source_state(source, last_message_id)
        VALUES(?, ?) ON CONFLICT(source) DO UPDATE SET
        last_message_id = MAX(last_message_id, excluded.last_message_id)""",
        (source, message_id))
    conn.commit()

def get_flag(conn, key):
    row = conn.execute("SELECT value FROM app_state WHERE key = ?", (key,)).fetchone()
    return row[0] if row else None

def set_flag(conn, key, value):
    conn.execute("""INSERT INTO app_state(key, value) VALUES(?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value""", (key, value))
    conn.commit()


def add_hourly_stats(conn, checked, matches, leads, errors):
    hour_start = datetime.now(timezone.utc).replace(
        minute=0, second=0, microsecond=0
    ).strftime("%Y-%m-%dT%H:00:00Z")
    conn.execute("""INSERT INTO hourly_stats(
        hour_start, checked, matches, leads, errors
    ) VALUES(?, ?, ?, ?, ?)
    ON CONFLICT(hour_start) DO UPDATE SET
        checked = checked + excluded.checked,
        matches = matches + excluded.matches,
        leads = leads + excluded.leads,
        errors = errors + excluded.errors""",
        (hour_start, checked, matches, leads, errors))
    conn.commit()
    return hour_start


def get_hourly_stats(conn, hour_start):
    row = conn.execute("""SELECT checked, matches, leads, errors
        FROM hourly_stats WHERE hour_start = ?""", (hour_start,)).fetchone()
    if row is None:
        return {"checked": 0, "matches": 0, "leads": 0, "errors": 0}
    return dict(zip(("checked", "matches", "leads", "errors"), row))


def clear_hourly_stats(conn, hour_start):
    conn.execute("DELETE FROM hourly_stats WHERE hour_start = ?", (hour_start,))
    conn.commit()
