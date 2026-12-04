import hashlib
import re


def content_fingerprint(text):
    """Hash exact message content after case and whitespace normalization."""
    normalized = re.sub(r"\s+", " ", (text or "").lower().replace("ё", "е")).strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def ensure_content_dedup_table(conn):
    conn.execute(
        """CREATE TABLE IF NOT EXISTS sent_lead_content (
            content_hash TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            message_id INTEGER NOT NULL,
            sent_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    conn.commit()


def was_content_sent(conn, text):
    content_hash = content_fingerprint(text)
    row = conn.execute(
        "SELECT 1 FROM sent_lead_content WHERE content_hash = ?",
        (content_hash,),
    ).fetchone()
    return row is not None


def remember_sent_content(conn, text, source, message_id):
    conn.execute(
        """INSERT OR IGNORE INTO sent_lead_content
           (content_hash, source, message_id) VALUES (?, ?, ?)""",
        (content_fingerprint(text), source, message_id),
    )
    conn.commit()
