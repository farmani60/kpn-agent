"""Centralized settings loaded from environment / .env file.

Single source of truth for every configurable value in the app.
Fails fast at startup if required values are missing.
"""
from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Interview angle: "I used pydantic-settings so the app fails fast with a clear error if env vars are missing, 
# rather than getting a cryptic None error deep in the code."


class Settings(BaseSettings):
    # --- Azure OpenAI ---
    azure_openai_endpoint: str
    azure_openai_api_key: str
    azure_openai_api_version: str = "2024-08-01-preview"
    azure_openai_chat_deployment: str = "gpt-4o"
    azure_openai_embed_deployment: str = "text-embedding-3-large"

    # --- Storage ---
    chroma_persist_dir: str = "./chroma_db"
    data_dir: str = "./data"

    # --- Retrieval ---
    top_k: int = 5
    chunk_size_tokens: int = 500
    chunk_overlap_tokens: int = 75

    # --- Ingestion limits ---
    news_max_articles: int = 25
    zakelijk_max_pages: int = 20
    annual_max_pages: int = 40

    # --- Logging ---
    log_level: str = "INFO"

    # --- KPN data sources ---
    news_url: str = "https://www.overons.kpn/nieuws/en"
    zakelijk_url: str = "https://www.kpn.com/zakelijk"
    annual_report_url: str = "https://annualreport2024.kpn"
    cla_pdf_url: str = (
        "https://jobs.kpn.com/uploads/KPN%20CLA%202024-2025%20EN%20apr%202024.pdf"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def chroma_dir(self) -> Path:
        p = Path(self.chroma_persist_dir).resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def data_path(self) -> Path:
        p = Path(self.data_dir).resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p


settings = Settings()  # type: ignore[call-arg]
