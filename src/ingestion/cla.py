"""Ingester for the KPN Collective Labour Agreement (CLA) PDF.

Strategy: download the PDF once, cache it, extract text per page using pypdf,
chunk by tokens, index into Chroma with rich metadata (page number, source URL).
Per-page metadata lets us cite specific pages in answers.
"""
from __future__ import annotations

import time
from io import BytesIO

from langchain_core.documents import Document
from pypdf import PdfReader

from src.config import settings
from src.ingestion.base import fetch_cached, token_chunks
from src.logging_setup import get_logger
from src.vectorstore import COLLECTIONS, add_documents

log = get_logger(__name__)

# Interview angle: "I hit S0 quota limits during development. 
# I added explicit pacing (sleep(8)) and capped pages at 15 as 
# a pragmatic workaround. In production with a higher tier,
# you'd remove both caps."

MAX_PAGES = 15            # S0 quota cap — see ARCHITECTURE.md
SLEEP_BETWEEN_DOCS = 8    # seconds — pace requests under S0 TPM limit


def ingest_cla() -> int:
    log.info("cla.ingest.start", url=settings.cla_pdf_url, max_pages=MAX_PAGES)
    raw = fetch_cached(settings.cla_pdf_url, suffix=".pdf")

    reader = PdfReader(BytesIO(raw))
    pages_to_use = reader.pages[:MAX_PAGES]

    # Build all docs first (no API calls yet)
    docs: list[Document] = []
    for page_num, page in enumerate(pages_to_use, start=1):
        text = (page.extract_text() or "").strip()
        if not text:
            continue
        for chunk_idx, chunk in enumerate(token_chunks(text)):
            docs.append(
                Document(
                    page_content=chunk,
                    metadata={
                        "source": "KPN CAO 2026-2027",
                        "source_type": "cla",
                        "url": settings.cla_pdf_url,
                        "page": page_num,
                        "chunk_id": f"p{page_num}_c{chunk_idx}",
                    },
                )
            )

    log.info("cla.chunks.prepared", total=len(docs))

    # Index one chunk at a time with explicit pacing
    total = 0
    for i, doc in enumerate(docs, start=1):
        add_documents(COLLECTIONS["cla"], [doc])
        total += 1
        if i % 5 == 0:
            log.info("cla.progress", indexed=i, of=len(docs))
        if i < len(docs):
            time.sleep(SLEEP_BETWEEN_DOCS)

    log.info("cla.ingest.done", chunks=total, pages=len(pages_to_use))
    return total
