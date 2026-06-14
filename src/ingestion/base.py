"""Shared utilities used by every ingester: token-based chunking and file caching."""
from __future__ import annotations

import hashlib
import time
from pathlib import Path

import requests
import tiktoken
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from src.config import settings

_enc = tiktoken.get_encoding("cl100k_base")

USER_AGENT = (
    "Mozilla/5.0 (compatible; KPN-GenAI-Demo/0.1; "
    "evaluation purposes only)"
)


def token_chunks(text: str, size: int | None = None, overlap: int | None = None) -> list[str]:
    """Split text into overlapping token windows. Token-based so it matches
    how the LLM and embedding model actually count input."""
    size = size or settings.chunk_size_tokens
    overlap = overlap or settings.chunk_overlap_tokens
    tokens = _enc.encode(text)
    out: list[str] = []
    start = 0
    while start < len(tokens):
        end = min(start + size, len(tokens))
        out.append(_enc.decode(tokens[start:end]))
        if end == len(tokens):
            break
        start = end - overlap
    return out


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    # Only retry on transient network errors. Don't retry 4xx — that's a bug, not a blip.
    retry=retry_if_exception_type((requests.ConnectionError, requests.Timeout)),
    reraise=True,
)
def fetch(url: str, *, timeout: int = 30) -> bytes:
    """HTTP GET with retry/backoff on network errors only.
    On HTTP errors, raises requests.HTTPError with the real status code in the message.
    """
    resp = requests.get(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "*/*"},
        timeout=timeout,
    )
    if resp.status_code >= 400:
        raise requests.HTTPError(
            f"GET {url} returned HTTP {resp.status_code}",
            response=resp,
        )
    return resp.content


def cache_path(url: str, suffix: str) -> Path:
    """Stable, content-addressable path under data/cache. The hash of the URL
    is the filename so reruns reuse the same file."""
    cache_dir = settings.data_path / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha1(url.encode()).hexdigest()[:16]
    return cache_dir / f"{digest}{suffix}"


def fetch_cached(url: str, *, suffix: str = ".bin", max_age_seconds: int | None = None) -> bytes:
    """Fetch URL with on-disk cache. Set max_age_seconds=None to keep forever."""
    p = cache_path(url, suffix)
    if p.exists() and (
        max_age_seconds is None or (time.time() - p.stat().st_mtime) < max_age_seconds
    ):
        return p.read_bytes()
    data = fetch(url)
    p.write_bytes(data)
    return data
