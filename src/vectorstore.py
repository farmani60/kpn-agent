"""Thin wrapper around LangChain's Chroma integration.

Each KPN data source gets its OWN collection. That makes:
  - citations trivial (collection name == source)
  - re-indexing one source possible without touching the others
  - simple per-source recall metrics in eval
"""
from __future__ import annotations

from langchain_chroma import Chroma
from langchain_core.documents import Document

from src.config import settings
from src.llm import get_embeddings

# Interview angle: "Each data source gets its own collection so I can re-index the CLA without touching the news index, and citations are trivial — the collection name tells you
#  exactly where the text came from."

# Public constant: the canonical names every layer uses.
COLLECTIONS = {
    "news": "kpn_news",
    "zakelijk": "kpn_zakelijk",
    "annual": "kpn_annual_report",
    "cla": "kpn_cla",
}


def get_vectorstore(collection: str) -> Chroma:
    """Open (or create) a persistent Chroma collection."""
    if collection not in COLLECTIONS.values():
        raise ValueError(f"Unknown collection: {collection}")
    return Chroma(
        collection_name=collection,
        embedding_function=get_embeddings(),
        persist_directory=str(settings.chroma_dir),
    )


def add_documents(collection: str, docs: list[Document]) -> int:
    """Add docs to a collection. Returns count added."""
    if not docs:
        return 0
    vs = get_vectorstore(collection)
    vs.add_documents(docs)
    return len(docs)


def similarity_search(
    collection: str, query: str, k: int | None = None
) -> list[Document]:
    """Vector similarity search in one collection."""
    k = k or settings.top_k
    vs = get_vectorstore(collection)
    return vs.similarity_search(query, k=k)
