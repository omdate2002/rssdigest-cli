"""Markdown rendering and the rssdigest command line entry point."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import store
from .parse import load_items, parse_window

SUMMARY_LIMIT = 200


def read_sources(path):
    """Read one feed path per line, skipping blanks and ``#`` comments."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")]


def _summary(text):
    compact = " ".join(text.split())
    if len(compact) <= SUMMARY_LIMIT:
        return compact
    return compact[: SUMMARY_LIMIT - 3].rstrip() + "..."


def render_markdown(items, heading="RSS digest", limit=0):
    """Render items as a grouped Markdown page, newest entry first."""
    ordered = sorted(items, key=lambda item: item.published, reverse=True)
    if limit > 0:
        ordered = ordered[:limit]
    lines = [f"# {heading}", ""]
    if not ordered:
        lines.append("_No new items in this window._")
        return "\n".join(lines) + "\n"
    grouped = {}
    for item in ordered:
        grouped.setdefault(item.feed, []).append(item)
    for feed in sorted(grouped):
        lines.extend([f"## {feed}", ""])
        for item in grouped[feed]:
            stamp = item.published.strftime("%Y-%m-%d %H:%M")
            lines.append(f"- [{item.title}]({item.link}) - {stamp}")
            if item.summary:
                lines.append(f"  {_summary(item.summary)}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def build_parser():
    parser = argparse.ArgumentParser(
        prog="rssdigest",
        description="Collect RSS entries into a deduplicated Markdown digest.",
    )
    parser.add_argument("feeds", help="file listing one feed path per line")
    parser.add_argument("--since", default="24h", help="window such as 90m, 24h or 7d")
    parser.add_argument("--db", default="digest.sqlite3", help="sqlite ledger path")
    parser.add_argument("--out", default="-", help="output file, or - for stdout")
    parser.add_argument("--title", default="RSS digest", help="heading used in the page")
    parser.add_argument("--limit", type=int, default=0, help="cap rendered entries, 0 keeps all")
    parser.add_argument("--dry-run", action="store_true", help="report counts without writing")
    return parser


def run(args):
    sources = read_sources(args.feeds)
    cutoff = parse_window(args.since)
    candidates = load_items(sources, cutoff)
    if args.dry_run:
        print(f"candidates: {len(candidates)} (dry run, nothing written)", file=sys.stderr)
        return 0
    conn = store.connect(args.db)
    try:
        fresh = store.insert_items(conn, candidates)
        store.record_run(conn, len(candidates), len(fresh))
    finally:
        conn.close()
    document = render_markdown(fresh, heading=args.title, limit=args.limit)
    if args.out == "-":
        sys.stdout.write(document)
    else:
        Path(args.out).write_text(document, encoding="utf-8")
        print(f"wrote {args.out} ({len(fresh)} entries)", file=sys.stderr)
    return 0


def main(argv=None):
    args = build_parser().parse_args(argv)
    return run(args)
