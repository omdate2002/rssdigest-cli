import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from rssdigest import store
from rssdigest.digest import render_markdown
from rssdigest.parse import Item, parse_feed, parse_window

FEED = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Notes</title>
    <item>
      <title>Online backups with sqlite3</title>
      <link>https://digest.invalid/backups</link>
      <guid>entry-1</guid>
      <pubDate>Tue, 02 Jan 2024 09:00:00 GMT</pubDate>
      <description>   Online backup   API notes  </description>
    </item>
    <item>
      <title>Untimed entry</title>
      <link>https://digest.invalid/untimed</link>
      <guid>entry-2</guid>
    </item>
  </channel>
</rss>
"""


class WindowTest(unittest.TestCase):
    def test_hours_window(self):
        now = datetime(2024, 1, 5, 12, tzinfo=timezone.utc)
        self.assertEqual(parse_window("24h", now), now - timedelta(hours=24))

    def test_minutes_window(self):
        now = datetime(2024, 1, 5, 12, tzinfo=timezone.utc)
        self.assertEqual(parse_window("90m", now), now - timedelta(minutes=90))

    def test_rejects_unknown_unit(self):
        with self.assertRaises(ValueError):
            parse_window("3w")


class ParseFeedTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.path = Path(self.tmp.name) / "notes.xml"
        self.path.write_text(FEED, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_reads_channel_items(self):
        items = parse_feed(self.path)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].feed, "Notes")
        self.assertEqual(items[0].title, "Online backups with sqlite3")

    def test_guid_is_stable(self):
        first = parse_feed(self.path)[0]
        second = parse_feed(self.path)[0]
        self.assertEqual(first.guid, second.guid)
        self.assertEqual(len(first.guid), 40)


class StoreTest(unittest.TestCase):
    def test_duplicate_guid_skipped(self):
        with TemporaryDirectory() as tmp:
            conn = store.connect(Path(tmp) / "ledger.sqlite3")
            stamp = datetime(2024, 1, 5, tzinfo=timezone.utc)
            item = Item("g1", "Notes", "Title", "https://digest.invalid/a", stamp, "body")
            self.assertEqual(len(store.insert_items(conn, [item])), 1)
            self.assertEqual(len(store.insert_items(conn, [item])), 0)
            conn.close()


class RenderTest(unittest.TestCase):
    def test_groups_by_feed(self):
        stamp = datetime(2024, 1, 5, 8, 30, tzinfo=timezone.utc)
        items = [Item("g1", "Notes", "First", "https://digest.invalid/a", stamp, "short body")]
        text = render_markdown(items, heading="Daily")
        self.assertIn("# Daily", text)
        self.assertIn("## Notes", text)
        self.assertIn("- [First](https://digest.invalid/a) - 2024-01-05 08:30", text)

    def test_empty_window(self):
        self.assertIn("No new items", render_markdown([]))


if __name__ == "__main__":
    unittest.main()
