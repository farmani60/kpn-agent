"""LangChain tools exposed to the agent.

Each tool wraps a similarity search in one Chroma collection. Tools return
both the retrieved text AND the source metadata so the agent can cite.

We expose two production-ready tools (News, CLA) and stub two more for
later iteration (Zakelijk, Annual Report). Adding the others later is a
one-file change.
"""
from __future__ import annotations

import json

from langchain_core.tools import tool

from src.vectorstore import COLLECTIONS, similarity_search


def _format_hits(collection: str, query: str, k: int = 5) -> str:
    """Run search, return a JSON-encoded list of {text, source, url, chunk_id}.
    JSON is friendlier than plain prose because the agent can parse and re-use
    the structured citations downstream."""
    hits = similarity_search(collection, query, k=k)
    payload = [
        {
            "text": h.page_content,
            "source": h.metadata.get("source", ""),
            "url": h.metadata.get("url", ""),
            "chunk_id": h.metadata.get("chunk_id", ""),
            "page": h.metadata.get("page"),
        }
        for h in hits
    ]
    return json.dumps(payload, ensure_ascii=False)


@tool
def search_kpn_news(query: str) -> str:
    """Search recent KPN press releases, company news, and corporate announcements.
    Use this for questions about recent events, deals, products launches,
    leadership statements, financial highlights as reported in press releases.
    Returns JSON list of {text, source, url, chunk_id}.
    """
    return _format_hits(COLLECTIONS["news"], query)


@tool
def search_kpn_cla(query: str) -> str:
    """Search the KPN Collective Labour Agreement (CLA) 2024-2025.
    Use this for questions about KPN employment terms, salary scales,
    working hours, leave, benefits, pension, training budget, notice periods.
    Returns JSON list of {text, source, url, page, chunk_id}.
    """
    return _format_hits(COLLECTIONS["cla"], query)


ALL_TOOLS = [search_kpn_news, search_kpn_cla]
