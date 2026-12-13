"""WARC file writer — the format Internet Archive ingests into the Wayback Machine."""

from __future__ import annotations

import hashlib
import io
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from warcio.warcwriter import WARCWriter
from warcio.statusandheaders import StatusAndHeaders

from rich.console import Console

from .crawler import CrawlResult

console = Console(stderr=True)


def _headers_list(headers: dict[str, str]) -> list[tuple[str, str]]:
    # warcio wants a case-preserving list of tuples.
    return [(k, v) for k, v in headers.items()]


def build_warc(result: CrawlResult, out_path: Path) -> Path:
    """Write a gzipped WARC containing a request/response record per URL."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    start = urlparse(result.start_url)

    with out_path.open("wb") as fh:
        writer = WARCWriter(fh, gzip=True)

        info_payload = io.BytesIO(
            (
                f"software: sitegrab/0.1\r\n"
                f"format: WARC File Format 1.0\r\n"
                f"description: mirror of {result.start_url}\r\n"
                f"conformsTo: http://bibnum.bnf.fr/WARC/WARC_ISO_28500_version1_latestdraft.pdf\r\n"
            ).encode("utf-8")
        )
        writer.write_record(
            writer.create_warc_record(
                result.start_url,
                "warcinfo",
                payload=info_payload,
                warc_headers_dict={"WARC-Date": now},
            )
        )

        for page in result.pages:
            parsed = urlparse(page.url)
            request_headers = StatusAndHeaders(
                "200 OK",
                [
                    ("User-Agent", "sitegrab/0.1"),
                    ("Host", parsed.netloc),
                    ("Accept", "*/*"),
                ],
                protocol="HTTP/1.1",
            )
            target = parsed.path or "/"
            if parsed.query:
                target += f"?{parsed.query}"
            request_payload = io.BytesIO(
                f"GET {target} HTTP/1.1\r\n"
                f"Host: {parsed.netloc}\r\n"
                f"User-Agent: sitegrab/0.1\r\n"
                f"Accept: */*\r\n\r\n".encode("utf-8")
            )
            writer.write_record(
                writer.create_warc_record(
                    page.url,
                    "request",
                    payload=request_payload,
                    http_headers=request_headers,
                    warc_headers_dict={"WARC-Date": now},
                )
            )

            status_line = f"{page.status} {'OK' if page.status == 200 else 'Error'}"
            response_headers = StatusAndHeaders(
                status_line,
                _headers_list(page.headers),
                protocol="HTTP/1.1",
            )
            payload = io.BytesIO(page.body)
            writer.write_record(
                writer.create_warc_record(
                    page.url,
                    "response",
                    payload=payload,
                    http_headers=response_headers,
                    warc_headers_dict={"WARC-Date": now},
                )
            )

    digest = hashlib.sha256(out_path.read_bytes()).hexdigest()[:16]
    console.print(f"[green]WARC written to[/green] {out_path} [dim](sha256:{digest})[/dim]")
    return out_path
