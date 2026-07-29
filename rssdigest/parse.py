"""Feed loading and time-window parsing for rssdigest."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from xml.etree import ElementTree

WINDOW_RE = re.compile(r"^(\d+)([mhd])$")
UNIT_SECONDS = {"m": 60, "h": 3600, "d": 86400}
DC_DATE = "{http://purl.org/dc/elements/1.1/}date"


@dataclass(frozen=True)
class Item:
    """A single feed entry reduced to the fields a digest needs."""

    guid: str
    feed: str
    title: str
    link: str
    published: datetime
    summary: str


def parse_window(text, now=None):
    """Turn a window such as ``24h`` or ``7d`` into an absolute cutoff."""
    match = WINDOW_RE.match(text.strip().lower())
    if match is None:
        raise ValueError(f"unsupported window: {text!r}")
    amount, unit = match.groups()
    base = now or datetime.now(timezone.utc)
    return base - timedelta(seconds=int(amount) * UNIT_SECONDS[unit])


def _text(node, tag, default=""):
    child = node.find(tag)
    if child is None or not child.text:
        return default
    return child.text.strip()


def _as_utc(value):
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def _parse_date(raw, fallback):
    if not raw:
        return fallback
    try:
        return _as_utc(parsedate_to_datetime(raw))
    except (TypeError, ValueError):
        pass
    try:
        return _as_utc(datetime.fromisoformat(raw.replace("Z", "+00:00")))
    except ValueError:
        return fallback


def _guid(entry, link, title):
    raw = _text(entry, "guid") or link or title
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def parse_feed(source, now=None):
    """Parse one local feed file into :class:`Item` records."""
    path = Path(source)
    root = ElementTree.fromstring(path.read_bytes())
    channel = root.find("channel")
    feed_name = _text(channel, "title", path.stem) if channel is not None else path.stem
    fallback = now or datetime.now(timezone.utc)
    items = []
    for entry in root.iter("item"):
        link = _text(entry, "link")
        title = _text(entry, "title", "(untitled)")
        stamp = _parse_date(_text(entry, "pubDate") or _text(entry, DC_DATE), fallback)
        items.append(
            Item(
                guid=_guid(entry, link, title),
                feed=feed_name,
                title=title,
                link=link,
                published=stamp,
                summary=_text(entry, "description"),
            )
        )
    return items


def load_items(source_list, since, now=None):
    """Parse every listed feed and keep items at or after ``since``."""
    selected = []
    for source in source_list:
        for item in parse_feed(source, now):
            if item.published >= since:
                selected.append(item)
    return selected
