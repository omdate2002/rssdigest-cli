# rssdigest-cli

`rssdigest` collects RSS entries into a single Markdown page. It reads a text
file listing feed paths, keeps only items inside a time window, and renders them
grouped by feed. A SQLite ledger stores every guid it has already emitted, so
overlapping runs stay idempotent. The package uses the standard library only.

```console
$ python -m rssdigest feeds.txt --since 24h --out digest.md
wrote digest.md (4 entries)

$ sed -n '1,9p' digest.md
# RSS digest

## Notes

- [VACUUM INTO for live backups](https://sqlite.org/lang_vacuum.html) - 2024-01-05 09:12
  VACUUM INTO writes a consistent copy of an open database into a single file.

## Systems
```

## Quick start

1. List one feed file per line in `feeds.txt`; blank lines and `#` comments are ignored.
2. Run the digest with a window such as `90m`, `24h` or `7d`.
3. Publish `digest.md` wherever your notes live; the ledger keeps it stable.

```console
python -m rssdigest feeds.txt --since 7d --db ledger.sqlite3 --out digest.md
```

## How it works

- `rssdigest/parse.py` parses each feed with `xml.etree.ElementTree`, derives a
  sha1 guid from `<guid>`, the link, or the title, and normalises dates to UTC.
- `rssdigest/store.py` keeps an `items` table keyed by guid plus a `runs` table
  that records candidates and inserts per invocation.
- `rssdigest/digest.py` renders the Markdown page and exposes the CLI.

## Options

| Flag | Default | Meaning |
| --- | --- | --- |
| `--since` | `24h` | Window accepting `<n>m`, `<n>h`, `<n>d` |
| `--db` | `digest.sqlite3` | SQLite ledger path |
| `--out` | `-` | Output file, `-` writes to stdout |
| `--title` | `RSS digest` | Heading of the generated page |
| `--limit` | `0` | Cap rendered entries, `0` keeps all |
| `--dry-run` | off | Report candidate count, write nothing |

## Output format

Entries are sorted newest first and grouped under `## <feed title>`. Each bullet
carries the link and a UTC timestamp; descriptions are collapsed to one line and
truncated at 200 characters. An empty window renders a single italic notice.

## Project layout

```text
rssdigest/parse.py    feed parsing and window arithmetic
rssdigest/store.py    sqlite ledger and dedupe
rssdigest/digest.py   markdown rendering and CLI
tests/                unittest suite
```

## Development

```console
python -m unittest discover -s tests -v
```

## Limitations

Feeds are read from local files; fetching remote URLs is out of scope. Only RSS
2.0 `<item>` elements are recognised, and entries without a date fall back to
the run timestamp, which can surface them in more than one window.
