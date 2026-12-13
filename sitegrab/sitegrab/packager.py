"""Rewrite crawled pages to relative URLs and write the final mirror / zip."""

from __future__ import annotations

import io
import shutil
import zipfile
from pathlib import Path

from rich.console import Console

from . import parser
from .crawler import CrawlResult

console = Console(stderr=True)


def build_mirror(result: CrawlResult, out_dir: Path) -> Path:
    """Write the final mirror into *out_dir* with rewritten relative URLs."""
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    mapping = result.mapping
    for page in result.pages:
        target = out_dir / page.path
        target.parent.mkdir(parents=True, exist_ok=True)

        if page.is_html or page.is_css:
            text = page.body.decode("utf-8", "replace")
            if page.is_html:
                text = parser.rewrite_html(text, page.url, page.path, mapping)
            else:
                text = parser.rewrite_css(text, page.url, page.path, mapping)
            target.write_text(text, encoding="utf-8")
        else:
            target.write_bytes(page.body)

    console.print(f"[green]Mirror written to[/green] {out_dir}")
    return out_dir


def build_zip(mirror_dir: Path, zip_path: Path) -> Path:
    """Zip the mirror directory (self-contained, uploadable archive)."""
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for file in sorted(mirror_dir.rglob("*")):
            if file.is_file():
                zf.write(file, file.relative_to(mirror_dir).as_posix())
    console.print(f"[green]Zip archive written to[/green] {zip_path}")
    return zip_path


def zip_bytes(mirror_dir: Path) -> bytes:
    """Return the mirror as an in-memory zip (used before upload)."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for file in sorted(mirror_dir.rglob("*")):
            if file.is_file():
                zf.write(file, file.relative_to(mirror_dir).as_posix())
    return buf.getvalue()
