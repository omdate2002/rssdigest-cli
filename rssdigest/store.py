"""SQLite ledger that keeps feed entries from repeating across digests."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    guid      TEXT PRIMARY KEY,
    feed      TEXT NOT NULL,
    title     TEXT NOT NULL,
    link      TEXT NOT NULL,
    published TEXT NOT NULL,
    summary   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS runs (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    candidates INTEGER NOT NULL,
    inserted   INTEGER NOT NULL
);
"""


def connect(path):
    """Open the ledger, creating the database and tables when missing."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target)
    conn.executescript(SCHEMA)
    return conn


def insert_items(conn, items):
    """Insert unseen items by guid and return only the rows that were new."""
    known = {row[0] for row in conn.execute("SELECT guid FROM items")}
    fresh = [item for item in items if item.guid not in known]
    rows = [
        (item.guid, item.feed, item.title, item.link, item.published.isoformat(), item.summary)
        for item in fresh
    ]
    conn.executemany("INSERT OR IGNORE INTO items VALUES (?, ?, ?, ?, ?, ?)", rows)
    conn.commit()
    return fresh


def record_run(conn, candidates, inserted):
    """Append one row describing the counts observed by this invocation."""
    conn.execute(
        "INSERT INTO runs (started_at, candidates, inserted) VALUES (?, ?, ?)",
        (datetime.now(timezone.utc).isoformat(), candidates, inserted),
    )
    conn.commit()
