"""Command-line interface for sitegrab."""

from __future__ import annotations

import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import click
from rich.console import Console

from . import __version__
from .crawler import CrawlOptions, crawl
from .packager import build_mirror, build_zip
from .uploader import UploadError, upload_file
from .warc import build_warc

console = Console(stderr=True)


@click.command()
@click.argument("url")
@click.option("--out", "-o", "out_dir", type=click.Path(path_type=Path), default=None,
              help="Output directory (default: ./<host>-mirror).")
@click.option("--format", "fmt", type=click.Choice(["zip", "warc", "both", "dir"]),
              default="both", show_default=True,
              help="Archive format: zip only, WARC only, both, or just the directory.")
@click.option("--max-depth", type=int, default=5, show_default=True,
              help="Maximum link depth to follow.")
@click.option("--max-pages", type=int, default=500, show_default=True,
              help="Maximum number of pages/resources to fetch.")
@click.option("--delay", type=float, default=0.0, show_default=True,
              help="Seconds to wait between requests.")
@click.option("--concurrency", type=int, default=8, show_default=True,
              help="Number of parallel requests.")
@click.option("--timeout", type=float, default=30.0, show_default=True,
              help="Per-request timeout in seconds.")
@click.option("--subdomains/--no-subdomains", default=False, show_default=True,
              help="Also mirror links on subdomains of the target host.")
@click.option("--robots/--no-robots", default=False, show_default=True,
              help="Respect robots.txt disallow rules.")
@click.option("--upload", "upload", is_flag=True, default=False,
              help="Upload the resulting archive to archive.org (needs S3 keys).")
@click.option("--identifier", default=None,
              help="Internet Archive item identifier (default: sitegrab-<host>-<date>).")
@click.option("--ia-access", default=None, help="Internet Archive S3 access key.")
@click.option("--ia-secret", default=None, help="Internet Archive S3 secret key.")
@click.option("--user-agent", default=None, help="Custom User-Agent string.")
@click.version_option(__version__, prog_name="sitegrab")
def main(url: str, out_dir: Path | None, fmt: str, max_depth: int, max_pages: int,
         delay: float, concurrency: int, timeout: float, subdomains: bool,
         robots: bool, upload: bool, identifier: str | None,
         ia_access: str | None, ia_secret: str | None, user_agent: str | None) -> None:
    """Mirror a website with all its dependencies for local use or Wayback Machine upload.

    \b
    Examples:
      sitegrab https://example.com
      sitegrab https://example.com --format warc --upload
    """
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise click.BadParameter(f"Not an http(s) URL: {url}")

    host = parsed.netloc.split("@")[-1].rsplit(":", 1)[0]
    if out_dir is None:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
        out_dir = Path(f"{host}-{stamp}-mirror")

    options = CrawlOptions(
        max_depth=max_depth,
        max_pages=max_pages,
        delay=delay,
        concurrency=max(1, min(concurrency, 32)),
        timeout=timeout,
        include_subdomains=subdomains,
        respect_robots=robots,
        **({"user_agent": user_agent} if user_agent else {}),
    )

    console.print(f"[bold]Mirroring[/bold] {url}")
    try:
        result = asyncio.run(crawl(url, out_dir, options))
    except KeyboardInterrupt:
        console.print("[yellow]Interrupted.[/yellow]")
        sys.exit(130)

    if not result.pages:
        console.print("[red]Nothing fetched. Check the URL.[/red]")
        sys.exit(1)

    console.print(
        f"Fetched [bold]{len(result.pages)}[/bold] resources"
        + (f", [red]{len(result.failed)} failed[/red]" if result.failed else "")
    )

    mirror_dir = out_dir if fmt == "dir" else out_dir / "site"
    build_mirror(result, mirror_dir)

    zip_path = out_dir / f"{host}-mirror.zip"
    warc_path = out_dir / f"{host}-mirror.warc.gz"

    if fmt in ("zip", "both"):
        build_zip(mirror_dir, zip_path)
    if fmt in ("warc", "both"):
        build_warc(result, warc_path)

    if upload:
        target = warc_path if fmt in ("warc", "both") else zip_path
        if not target.exists():
            console.print("[red]--upload requires --format warc or zip.[/red]")
            sys.exit(1)
        ident = identifier or f"sitegrab-{host}-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"
        try:
            upload_file(target, ident, access=ia_access, secret=ia_secret,
                        title=f"sitegrab mirror of {host}")
        except UploadError as exc:
            console.print(f"[red]Upload failed:[/red] {exc}")
            sys.exit(2)

    console.print("[bold green]Done.[/bold green]")


if __name__ == "__main__":
    main()
