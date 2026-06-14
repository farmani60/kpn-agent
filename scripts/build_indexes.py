"""Build (or rebuild) the Chroma vector indexes from public KPN data.

Run once after starting up:
    python -m scripts.build_indexes

Or only one source:
    python -m scripts.build_indexes --only cla
    python -m scripts.build_indexes --only news
"""
from __future__ import annotations

import argparse
import sys

from src.ingestion.cla import ingest_cla
from src.ingestion.news import ingest_news
from src.logging_setup import configure_logging, get_logger

INGESTERS = {
    "cla": ingest_cla,
    "news": ingest_news,
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--only",
        choices=list(INGESTERS.keys()),
        default=None,
        help="Build only one collection. Default: all.",
    )
    args = parser.parse_args()

    configure_logging()
    log = get_logger("build_indexes")

    targets = [args.only] if args.only else list(INGESTERS.keys())
    total = 0
    for name in targets:
        log.info("ingest.start", source=name)
        try:
            n = INGESTERS[name]()
            total += n
            log.info("ingest.done", source=name, chunks=n)
        except Exception as e:  # noqa: BLE001
            log.error("ingest.failed", source=name, error=str(e))
    log.info("ingest.all.done", total_chunks=total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
