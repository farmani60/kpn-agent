"""Structured JSON logging via structlog. Production-friendly: every log line
is a JSON object that ships cleanly to Application Insights / Log Analytics.
"""
from __future__ import annotations

import logging
import sys

import structlog

from src.config import settings


# The big idea: Instead of plain text logs like "Error happened", 
# this file makes every log line a JSON object — so Azure (Application Insights) 
# can search, filter, and alert on them like a database.

def configure_logging() -> None:
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
    )

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, settings.log_level.upper(), logging.INFO)
        ),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name)
