"""Smoke test: verifies imports and that the agent can be built.
Does NOT hit Azure OpenAI or the public KPN sites — fast enough for CI."""
from __future__ import annotations

import os

# Set dummy creds BEFORE importing app modules
os.environ.setdefault("AZURE_OPENAI_ENDPOINT", "https://dummy.cognitiveservices.azure.com/")
os.environ.setdefault("AZURE_OPENAI_API_KEY", "dummy")


def test_imports() -> None:
    from src import agent, api, tools, vectorstore  # noqa: F401
    from src.ingestion import base, cla, news  # noqa: F401


def test_chunking() -> None:
    from src.ingestion.base import token_chunks

    text = "word " * 1500
    chunks = token_chunks(text, size=200, overlap=20)
    assert len(chunks) >= 2
    # Overlap means consecutive chunks share content
    assert chunks[0] != chunks[1]


def test_collections_constant() -> None:
    from src.vectorstore import COLLECTIONS

    assert "news" in COLLECTIONS
    assert "cla" in COLLECTIONS
    assert len(set(COLLECTIONS.values())) == len(COLLECTIONS)  # all unique
