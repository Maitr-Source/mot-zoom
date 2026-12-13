# sitegrab

Mirror an entire website — HTML, CSS, JS, images, fonts, and media — with all
URLs rewritten so the copy works offline, and package it for the
[Wayback Machine](https://web.archive.org).

## Install

```bash
python -m venv .venv
.venv/bin/pip install -e .
```

## Usage

```bash
# Mirror a site into ./example.com-20261020-mirror/
# (directory + zip + WARC by default)
sitegrab https://example.com

# Full mirror of a bigger site, polite pacing
sitegrab https://www.gnu.org --max-depth 5 --max-pages 500 --delay 0.2

# WARC only (the format Internet Archive ingests)
sitegrab https://example.com --format warc

# Mirror only the directory, no packaging
sitegrab https://example.com --format dir --out ./mirror
```

### Options

| Flag | Default | Meaning |
| --- | --- | --- |
| `--out, -o DIR` | `<host>-<date>-mirror` | Output directory |
| `--format` | `both` | `zip`, `warc`, `both`, or `dir` |
| `--max-depth N` | `5` | Link hops to follow (page links only; assets are always collected) |
| `--max-pages N` | `500` | Cap on fetched resources |
| `--delay S` | `0` | Seconds between requests |
| `--concurrency N` | `8` | Parallel requests |
| `--subdomains` | off | Also follow links on subdomains |
| `--robots` | off | Respect robots.txt disallow rules |
| `--user-agent STR` | sitegrab/0.1 | Custom User-Agent |
| `--upload` | off | Upload the archive to archive.org |
| `--identifier ID` | auto | Internet Archive item identifier |
| `--ia-access / --ia-secret` | env | Internet Archive S3 keys |

## Output

```
example.com-20261020-mirror/
├── site/                       # self-contained mirror, relative URLs
│   ├── index.html
│   ├── layout.min.css
│   └── graphics/logo.png
├── example.com-mirror.zip      # the same mirror, zipped
└── example.com-mirror.warc.gz  # WARC for Internet Archive ingest
```

The mirror keeps the site's original path structure, rewrites every internal
link, `srcset`, CSS `url(...)` and `@import` to be relative to the referencing
file, and leaves links to pages that were not fetched (or external sites) as
absolute URLs so they still open the live web.

## Uploading to the Wayback Machine

The Wayback Machine ingests **WARC** files. Three options:

### 1. Automatic upload

Get S3-like keys from <https://archive.org/account/s3.php>, then:

```bash
export IA_S3_ACCESS=your_access_key
export IA_S3_SECRET=your_secret_key
sitegrab https://example.com --format warc --upload --identifier my-example-mirror
```

### 2. Manual upload

Upload `*-mirror.warc.gz` at <https://archive.org/upload/> (drag & drop). Set
the item's mediatype to `data` and add a meaningful title. Internet Archive
processes uploaded WARCs through their ingest pipeline; the capture becomes
searchable in the Wayback Machine after review — this can take a while and is
not guaranteed for every item.

### 3. If the site is still live

For a site that is still online, the simplest path is Save Page Now:
<https://web.archive.org/save/URL> (or the
[SPN2 API](https://archive.org/developers/save-api.html)) — the Wayback
Machine crawls the live site itself. Use sitegrab when the site is going away,
has paywalled/authenticated pages you can reach, or you need a local copy.

## Limits

- Sites that build their DOM entirely with JavaScript are only mirrored as
  their static HTML shell; use a headless-browser scraper for those.
- Login-walled pages are not handled (no cookie/session support yet).
- Same-host only by default; `--subdomains` widens the scope.

## License

MIT
