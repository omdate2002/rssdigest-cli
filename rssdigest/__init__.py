"""rssdigest: collect RSS items into a deduplicated Markdown digest."""

__version__ = "0.2.0"

from .parse import Item, load_items, parse_feed, parse_window

__all__ = ["Item", "load_items", "parse_feed", "parse_window", "__version__"]
