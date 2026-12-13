"""URL extraction and rewriting for HTML and CSS."""

from __future__ import annotations

import posixpath
import re
import warnings
from urllib.parse import urldefrag, urljoin, urlparse

from bs4 import BeautifulSoup

try:
    from bs4 import XMLParsedAsHTMLWarning
except ImportError:  # bs4 < 4.13
    from bs4.XMLParsedAsHTMLWarning import XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

# Tags/attributes that reference a URL in HTML.
_HTML_ATTRS: list[tuple[str, str]] = [
    ("a", "href"),
    ("link", "href"),
    ("script", "src"),
    ("img", "src"),
    ("img", "srcset"),
    ("source", "src"),
    ("source", "srcset"),
    ("video", "src"),
    ("video", "poster"),
    ("audio", "src"),
    ("iframe", "src"),
    ("embed", "src"),
    ("object", "data"),
    ("form", "action"),
    ("use", "href"),
    ("use", "xlink:href"),
    ("area", "href"),
    ("track", "src"),
]

_CSS_URL_RE = re.compile(
    r"""url\(\s*(?P<quote>['"]?)(?P<url>[^'")]+)(?P=quote)\s*\)""",
    re.IGNORECASE,
)
_CSS_IMPORT_RE = re.compile(
    r"""@import\s+(?P<quote>['"])(?P<url>[^'"]+)(?P=quote)""",
    re.IGNORECASE,
)

# Attributes holding a literal URL (not a resource reference to rewrite).
_SKIP_SCHEMES = ("javascript:", "mailto:", "tel:", "data:", "about:", "blob:", "#")


def _soup(text: str) -> BeautifulSoup:
    """Parse markup with the HTML parser, or the XML parser for XML documents."""
    head = text.lstrip()[:512].lower()
    if head.startswith(("<?xml", "<rss", "<feed", "<atom")):
        return BeautifulSoup(text, "xml")
    return BeautifulSoup(text, "lxml")


def is_crawlable(url: str) -> bool:
    """True if the URL points at something we can fetch over HTTP(S)."""
    url = url.strip().lower()
    if not url or url.startswith(_SKIP_SCHEMES):
        return False
    return urlparse(url).scheme in ("http", "https", "")


def resolve(base: str, href: str) -> str | None:
    """Resolve *href* against *base*. Returns None for non-HTTP or empty results."""
    if href is None:
        return None
    href = href.strip()
    if not is_crawlable(href):
        return None
    absolute, _ = urldefrag(urljoin(base, href))
    parsed = urlparse(absolute)
    if parsed.scheme not in ("http", "https"):
        return None
    if not parsed.netloc:
        return None
    return absolute


def url_to_path(target_url: str) -> str:
    """Map an absolute URL to a relative file path inside the mirror directory.

    Pages become ``.../index.html``, assets keep their name. Query strings are
    preserved as a filename suffix so distinct variants never collide.
    """
    parsed = urlparse(target_url)

    path = parsed.path or "/"
    if path.endswith("/"):
        path = path + "index.html"
    elif not posixpath.splitext(path)[1]:
        path = path + "/index.html"

    path = path.lstrip("/") or "index.html"

    if parsed.query:
        # Query strings become part of the filename (sanitised).
        safe = re.sub(r"[^A-Za-z0-9._-]", "_", parsed.query)
        stem, ext = posixpath.splitext(path)
        path = f"{stem}__{safe}{ext or '.html'}"

    return path


def extract_links(html: str, base_url: str) -> list[str]:
    """Return every absolute HTTP(S) URL referenced by *html*."""
    soup = _soup(html)
    found: set[str] = set()

    for tag, attr in _HTML_ATTRS:
        for node in soup.find_all(tag):
            value = node.get(attr)
            if not value:
                continue
            if attr == "srcset":
                for candidate in value.split(","):
                    resolved = resolve(base_url, candidate.strip().split(" ")[0])
                    if resolved:
                        found.add(resolved)
            else:
                resolved = resolve(base_url, value)
                if resolved:
                    found.add(resolved)

    for node in soup.find_all(style=True):
        for match in _CSS_URL_RE.finditer(node["style"]):
            resolved = resolve(base_url, match.group("url"))
            if resolved:
                found.add(resolved)

    return sorted(found)


def extract_css_links(css: str, base_url: str) -> list[str]:
    """Return every absolute HTTP(S) URL referenced by a stylesheet."""
    found: set[str] = set()
    for regex in (_CSS_URL_RE, _CSS_IMPORT_RE):
        for match in regex.finditer(css):
            resolved = resolve(base_url, match.group("url"))
            if resolved:
                found.add(resolved)
    return sorted(found)


def _local_ref(target_path: str, from_path: str) -> str:
    """Path of *target_path* relative to the directory holding *from_path*."""
    rel = posixpath.relpath(target_path, posixpath.dirname(from_path) or ".")
    return rel


def rewrite_html(html: str, base_url: str, page_path: str, mapping: dict[str, str]) -> str:
    """Rewrite every URL in *html* to a path relative to *page_path* in the mirror."""
    soup = _soup(html)

    def remap(value: str) -> str | None:
        resolved = resolve(base_url, value)
        if not resolved:
            return None
        target = mapping.get(resolved)
        if target:
            return _local_ref(target, page_path)
        # Not mirrored: fall back to the absolute URL so the link still works.
        return resolved

    for tag, attr in _HTML_ATTRS:
        for node in soup.find_all(tag):
            value = node.get(attr)
            if not value:
                continue
            if attr == "srcset":
                parts = []
                for candidate in value.split(","):
                    pieces = candidate.strip().split(" ")
                    local = remap(pieces[0])
                    if local:
                        pieces[0] = local
                    parts.append(" ".join(pieces))
                node[attr] = ", ".join(parts)
            else:
                local = remap(value)
                if local:
                    node[attr] = local

    for node in soup.find_all(style=True):
        node["style"] = rewrite_css(node["style"], base_url, page_path, mapping)

    for node in soup.find_all("style"):
        if node.string:
            node.string.replace_with(rewrite_css(node.string, base_url, page_path, mapping))

    out = str(soup)
    base_tag = soup.find("base")
    if base_tag is not None:
        # A <base href> would make every relative link resolve off-site.
        out = out.replace(str(base_tag), "")
    return out


def rewrite_css(css: str, base_url: str, page_path: str, mapping: dict[str, str]) -> str:
    """Rewrite url(...) and @import references in a stylesheet to local paths."""

    def repl(match: re.Match) -> str:
        resolved = resolve(base_url, match.group("url"))
        if not resolved:
            return match.group(0)
        target = mapping.get(resolved)
        ref = _local_ref(target, page_path) if target else resolved
        quote = match.group("quote") or ""
        return f"url({quote}{ref}{quote})"

    out = _CSS_URL_RE.sub(repl, css)

    def import_repl(match: re.Match) -> str:
        resolved = resolve(base_url, match.group("url"))
        if not resolved:
            return match.group(0)
        target = mapping.get(resolved)
        ref = _local_ref(target, page_path) if target else resolved
        quote = match.group("quote")
        return f"@import {quote}{ref}{quote}"

    return _CSS_IMPORT_RE.sub(import_repl, out)
