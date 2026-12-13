"""Upload a finished archive to Internet Archive (archive.org)."""

from __future__ import annotations

import os
from pathlib import Path

import httpx
from rich.console import Console

console = Console(stderr=True)

S3_ENDPOINT = "https://s3.us.archive.org"


class UploadError(RuntimeError):
    pass


def _credentials(access: str | None, secret: str | None) -> tuple[str, str]:
    access = access or os.environ.get("IA_S3_ACCESS") or os.environ.get("IA_ACCESS_KEY")
    secret = secret or os.environ.get("IA_S3_SECRET") or os.environ.get("IA_SECRET_KEY")
    if not access or not secret:
        raise UploadError(
            "Missing Internet Archive credentials. Set IA_S3_ACCESS / IA_S3_SECRET "
            "env vars (S3-like keys from https://archive.org/account/s3.php) "
            "or pass --ia-access / --ia-secret."
        )
    return access, secret


def upload_file(
    file_path: Path,
    identifier: str,
    *,
    access: str | None = None,
    secret: str | None = None,
    title: str | None = None,
    description: str = "",
) -> str:
    """Upload *file_path* as *identifier*/*filename* to an IA item. Returns the item URL."""
    access_key, secret_key = _credentials(access, secret)
    filename = file_path.name
    url = f"{S3_ENDPOINT}/{identifier}/{filename}"

    headers = {
        "Authorization": f"LOW {access_key}:{secret_key}",
        "x-archive-auto-make-bucket": "1",
        "x-archive-meta-title": title or identifier,
        "x-archive-meta-mediatype": "data",
        "x-archive-metacreator": "sitegrab",
    }
    if description:
        headers["x-archive-meta-description"] = description

    with file_path.open("rb") as fh:
        resp = httpx.put(url, headers=headers, content=fh, timeout=300, follow_redirects=True)

    if resp.status_code not in (200, 201, 204):
        raise UploadError(f"Upload failed ({resp.status_code}): {resp.text[:500]}")

    item_url = f"https://archive.org/details/{identifier}"
    console.print(f"[green]Uploaded to[/green] {item_url}")
    console.print(
        "[dim]WARCs reach the Wayback Machine after IA's ingest review; "
        "see https://archive.org/help/uploadfaq.php for details.[/dim]"
    )
    return item_url
