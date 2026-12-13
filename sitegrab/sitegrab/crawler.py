"""Async breadth-first website crawler with dependency collection."""

from __future__ import annotations

import asyncio
import heapq
import mimetypes
import posixpath
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

import httpx
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

from . import parser

DEFAULT_USER_AGENT = (
    "sitegrab/0.1 (+https://github.com/local/sitegrab; website mirroring tool)"
)

HTML_TYPES = ("text/html", "application/xhtml+xml")
CSS_TYPES = ("text/css",)

# Lower number = fetched sooner (within the same depth level).
PRIORITY_CSS_DEP = 0   # fonts/images referenced by a stylesheet
PRIORITY_ASSET = 1     # css/js/images referenced directly by a page
PRIORITY_PAGE = 2      # links to other pages

console = Console(stderr=True)


@dataclass
class Page:
    """A single fetched resource stored in the mirror."""

    url: str
    path: str
    status: int
    headers: dict[str, str]
    body: bytes
    content_type: str
    depth: int

    @property
    def is_html(self) -> bool:
        return self.content_type in HTML_TYPES

    @property
    def is_css(self) -> bool:
        return self.content_type in CSS_TYPES


@dataclass
class CrawlResult:
    start_url: str
    pages: list[Page] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)

    @property
    def mapping(self) -> dict[str, str]:
        return {p.url: p.path for p in self.pages}


@dataclass
class CrawlOptions:
    max_depth: int = 5
    max_pages: int = 500
    delay: float = 0.0
    concurrency: int = 8
    timeout: float = 30.0
    include_subdomains: bool = False
    respect_robots: bool = False
    user_agent: str = DEFAULT_USER_AGENT
    same_scheme: bool = False


def _content_type(headers: httpx.Headers) -> str:
    raw = headers.get("content-type", "")
    return raw.split(";")[0].strip().lower() or "application/octet-stream"


def _extension_for(url: str, content_type: str) -> str:
    guessed = posixpath.splitext(urlparse(url).path)[1]
    if guessed and len(guessed) <= 8:
        return guessed
    ext = mimetypes.guess_extension(content_type) or ""
    return ext or ".bin"


ASSET_EXTENSIONS = frozenset({
    ".css", ".js", ".mjs", ".map", ".png", ".jpg", ".jpeg", ".gif", ".svg",
    ".webp", ".avif", ".ico", ".bmp", ".woff", ".woff2", ".ttf", ".otf",
    ".eot", ".mp4", ".webm", ".mp3", ".ogg", ".wav", ".pdf", ".zip", ".gz",
})


def _is_asset(url: str) -> bool:
    return posixpath.splitext(urlparse(url).path.lower())[1] in ASSET_EXTENSIONS


def _unique_path(path: str, used: set[str]) -> str:
    """Return *path*, adding a ~N suffix if another URL already claimed it."""
    if path not in used:
        used.add(path)
        return path
    stem, ext = posixpath.splitext(path)
    n = 1
    while f"{stem}~{n}{ext}" in used:
        n += 1
    unique = f"{stem}~{n}{ext}"
    used.add(unique)
    return unique


def _in_scope(url: str, start: str, options: CrawlOptions) -> bool:
    start_host = urlparse(start).netloc.lower().split("@")[-1]
    host = urlparse(url).netloc.lower().split("@")[-1]
    start_host = start_host.rsplit(":", 1)[0]
    host = host.rsplit(":", 1)[0]
    if host == start_host:
        return True
    if options.include_subdomains:
        return host.endswith("." + start_host)
    return False


async def _load_robots(client: httpx.AsyncClient, start_url: str) -> list[str] | None:
    """Return disallowed path prefixes, or None if robots.txt is unavailable."""
    parsed = urlparse(start_url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    try:
        resp = await client.get(robots_url)
        if resp.status_code != 200:
            return None
    except httpx.HTTPError:
        return None

    rules: list[str] = []
    applies = False
    for line in resp.text.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line.lower().startswith(("user-agent:", "disallow:", "allow:")):
            continue
        field_name, _, value = line.partition(":")
        value = value.strip()
        field_name = field_name.strip().lower()
        if field_name == "user-agent":
            applies = value in ("*", "")
        elif field_name == "disallow" and applies and value:
            rules.append(value)
    return rules or None


async def crawl(start_url: str, out_dir: Path, options: CrawlOptions | None = None) -> CrawlResult:
    """Mirror *start_url* and its dependencies into *out_dir* (raw files)."""
    options = options or CrawlOptions()
    start_url = parser.resolve(start_url, start_url) or start_url
    out_dir.mkdir(parents=True, exist_ok=True)

    result = CrawlResult(start_url=start_url)
    mapping: dict[str, str] = {}
    used_paths: set[str] = set()
    visited: set[str] = set()
    frontier: list[tuple[int, int, str]] = []  # (priority, depth, url)
    heapq.heappush(frontier, (PRIORITY_ASSET, 0, start_url))
    lock = asyncio.Lock()
    robots_rules: list[str] | None = None

    headers = {"User-Agent": options.user_agent, "Accept": "*/*"}
    limits = httpx.Limits(max_connections=options.concurrency, max_keepalive_connections=options.concurrency)

    async with httpx.AsyncClient(
        headers=headers,
        timeout=options.timeout,
        follow_redirects=True,
        limits=limits,
        http2=False,
    ) as client:
        if options.respect_robots:
            robots_rules = await _load_robots(client, start_url)

        semaphore = asyncio.Semaphore(options.concurrency)
        stop = asyncio.Event()

        def robots_blocked(url: str) -> bool:
            if not robots_rules:
                return False
            path = urlparse(url).path or "/"
            return any(path.startswith(rule) for rule in robots_rules)

        async def fetch(url: str, depth: int) -> None:
            if stop.is_set() or url in visited or robots_blocked(url):
                return
            async with lock:
                if url in visited:
                    return
                visited.add(url)
            async with semaphore:
                if options.delay:
                    await asyncio.sleep(options.delay)
                try:
                    resp = await client.get(url)
                except httpx.HTTPError as exc:
                    async with lock:
                        result.failed.append(f"{url} ({type(exc).__name__})")
                    return

            final_url = str(resp.url)
            ctype = _content_type(resp.headers)
            path = parser.url_to_path(final_url)
            if not path.endswith(_extension_for(final_url, ctype)) and "." not in posixpath.basename(path):
                path += _extension_for(final_url, ctype)

            async with lock:
                if final_url in mapping or len(result.pages) >= options.max_pages:
                    stop.set()
                    return
                visited.add(final_url)
                path = _unique_path(path, used_paths)
                page = Page(
                    url=final_url,
                    path=path,
                    status=resp.status_code,
                    headers=dict(resp.headers),
                    body=resp.content,
                    content_type=ctype,
                    depth=depth,
                )
                result.pages.append(page)
                mapping[final_url] = path
                if len(result.pages) >= options.max_pages:
                    stop.set()

            if resp.status_code >= 400:
                return
            if page.is_html:
                links = parser.extract_links(page.body.decode("utf-8", "replace"), final_url)
                for link in links:
                    # Assets don't consume the depth budget — a page's
                    # dependencies are always collected, only link hops count.
                    if _is_asset(link):
                        _enqueue(link, depth, PRIORITY_ASSET)
                    else:
                        _enqueue(link, depth + 1, PRIORITY_PAGE)
            elif page.is_css:
                # Stylesheet dependencies jump the queue so fonts never get
                # starved by a pile of JS chunks discovered earlier.
                links = parser.extract_css_links(page.body.decode("utf-8", "replace"), final_url)
                for link in links:
                    _enqueue(link, depth, PRIORITY_CSS_DEP)

        def _enqueue(link: str, depth: int, priority: int) -> None:
            if stop.is_set() or depth > options.max_depth:
                return
            if link in visited:
                return
            if not _in_scope(link, start_url, options):
                return
            heapq.heappush(frontier, (priority, depth, link))

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console,
            transient=True,
        ) as progress:
            task_id = progress.add_task("Mirroring...", total=None)
            while frontier and not stop.is_set():
                batch = []
                while frontier and len(batch) < options.concurrency:
                    _priority, depth, url = heapq.heappop(frontier)
                    batch.append((url, depth))
                progress.update(task_id, total=len(visited) + len(frontier), completed=len(visited))
                await asyncio.gather(*(fetch(url, depth) for url, depth in batch))
            progress.update(task_id, total=len(visited), completed=len(visited))

    return result
