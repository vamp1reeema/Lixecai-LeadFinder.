import sqlite3
import unittest

from dedup import (
    content_fingerprint,
    ensure_content_dedup_table,
    remember_sent_content,
    was_content_sent,
)


class LeadDedupTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        ensure_content_dedup_table(self.conn)

    def tearDown(self):
        self.conn.close()

    def test_same_text_with_case_and_whitespace_changes_is_duplicate(self):
        original = "Нужен сайт для компании. Бюджет обсудим."
        remember_sent_content(self.conn, original, "channel_a", 123)
        self.assertTrue(
            was_content_sent(
                self.conn,
                "  НУЖЕН сайт   для компании.\nБюджет обсудим.  ",
            )
        )

    def test_different_text_is_not_duplicate(self):
        remember_sent_content(self.conn, "Нужен сайт для кафе.", "channel_a", 123)
        self.assertFalse(was_content_sent(self.conn, "Нужен сайт для клиники."))

    def test_fingerprint_is_stable(self):
        self.assertEqual(
            content_fingerprint("Текст  сообщения"),
            content_fingerprint("текст сообщения"),
        )


if __name__ == "__main__":
    unittest.main()
