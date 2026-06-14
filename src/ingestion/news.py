"""Ingester for KPN press releases / news.

Strategy: fetch the news listing page, harvest article URLs by following
anchors, fetch each article, extract main text via BeautifulSoup, chunk,
and index with metadata (title, url, date when discoverable).

Scraping is intentionally defensive: we cap the number of articles, cache
raw HTML on disk, and ignore extraction failures so one bad page doesn't
kill the whole run.
"""
from __future__ import annotations

from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
from langchain_core.documents import Document

from src.config import settings
from src.ingestion.base import fetch_cached, token_chunks
from src.logging_setup import get_logger
from src.vectorstore import COLLECTIONS, add_documents

log = get_logger(__name__)


def _is_article_link(href: str, base_host: str) -> bool:
    """Heuristic: only follow links on the same host that look like articles."""
    if not href or href.startswith("#"):
        return False
    parsed = urlparse(href)
    if parsed.netloc and parsed.netloc != base_host:
        return False
    # KPN article URLs typically contain /nieuws/ or /news/
    path = parsed.path.lower()
    return ("/nieuws/" in path or "/news/" in path) and len(path.rstrip("/").split("/")) >= 4


def _extract_main_text(html: bytes) -> tuple[str, str]:
    """Return (title, text) from an article HTML page."""
    soup = BeautifulSoup(html, "lxml")
    title = soup.title.string.strip() if soup.title and soup.title.string else ""
    # Strip script/style/nav/footer noise
    for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()
    # Prefer article/main element when present
    main = soup.find("article") or soup.find("main") or soup.body
    if main is None:
        return title, ""
    text = " ".join(p.get_text(" ", strip=True) for p in main.find_all(["p", "h1", "h2", "h3", "li"]))
    return title, text


def _discover_article_urls(listing_html: bytes, listing_url: str, limit: int) -> list[str]:
    soup = BeautifulSoup(listing_html, "lxml")
    base_host = urlparse(listing_url).netloc
    urls: list[str] = []
    seen: set[str] = set()
    for a in soup.find_all("a", href=True):
        href = urljoin(listing_url, a["href"])
        if _is_article_link(href, base_host) and href not in seen:
            seen.add(href)
            urls.append(href)
            if len(urls) >= limit:
                break
    return urls


def ingest_news() -> int:
    """Fetch the news listing, follow article links, index each article.

    Returns number of chunks indexed.
    """
    listing_url = settings.news_url
    log.info("news.ingest.start", url=listing_url, max=settings.news_max_articles)

    listing_html = fetch_cached(listing_url, suffix=".html", max_age_seconds=24 * 3600)
    article_urls = _discover_article_urls(listing_html, listing_url, settings.news_max_articles)
    log.info("news.discovered", count=len(article_urls))

    docs: list[Document] = []
    for url in article_urls:
        try:
            html = fetch_cached(url, suffix=".html", max_age_seconds=7 * 24 * 3600)
            title, text = _extract_main_text(html)
            if not text or len(text) < 200:
                continue
            for chunk_idx, chunk in enumerate(token_chunks(text)):
                docs.append(
                    Document(
                        page_content=chunk,
                        metadata={
                            "source": title or url,
                            "source_type": "news",
                            "url": url,
                            "chunk_id": f"{urlparse(url).path.strip('/')}_{chunk_idx}",
                        },
                    )
                )
        except Exception as e:  # noqa: BLE001
            log.warning("news.article.fail", url=url, error=str(e))

    n = add_documents(COLLECTIONS["news"], docs)
    log.info("news.ingest.done", chunks=n, articles=len(article_urls))
    return n
