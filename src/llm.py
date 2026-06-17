"""Factory functions for the LLM clients.

Chat reasoning -> Azure OpenAI (per the brief).
Embeddings    -> local multilingual sentence-transformer (sandbox quota workaround).
"""
from __future__ import annotations

from functools import lru_cache

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_openai import AzureChatOpenAI

from src.config import settings

# Normally, every time you call a function, it runs from scratch. @lru_cache remembers 
# what you got back last time and returns that instantly the next time you call it with
# the same arguments — skipping the work entirely.


@lru_cache(maxsize=1)
def get_chat_llm(temperature: float = 0.0) -> AzureChatOpenAI:
    """Azure OpenAI GPT-4o chat client. Cached - one per process."""
    return AzureChatOpenAI(
        azure_endpoint=settings.azure_openai_endpoint,
        api_key=settings.azure_openai_api_key,
        api_version=settings.azure_openai_api_version,
        azure_deployment=settings.azure_openai_chat_deployment,
        temperature=temperature,
        timeout=60,
        max_retries=6,
    )


@lru_cache(maxsize=1)
def get_embeddings() -> HuggingFaceEmbeddings:
    """Local multilingual sentence-transformer. No API, no rate limits.
    Returns 384-dim vectors that work for Dutch + English."""
    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True, "batch_size": 32},
    )

# This is Azure's text-embedding-3-large (3072 dimensions vs 384). It's commented out because Azure's free S0 tier hit rate limits during development.
# @lru_cache(maxsize=1)
# def get_embeddings() -> AzureOpenAIEmbeddings:
#     return AzureOpenAIEmbeddings(
#         azure_endpoint=settings.azure_openai_endpoint,
#         api_key=settings.azure_openai_api_key,
#         api_version=settings.azure_openai_api_version,
#         azure_deployment=settings.azure_openai_embed_deployment,
#         chunk_size=1,           # one chunk per HTTP request — minimum possible
#         max_retries=6,
#     )