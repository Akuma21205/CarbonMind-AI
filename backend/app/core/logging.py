"""
core/logging.py — Structured Logging Configuration

Sets up stdlib logging with a clean, consistent format.
Usage:
    from app.core.logging import get_logger
    logger = get_logger(__name__)
    logger.info("profile_agent started", user_id=1)
"""

import logging
import sys
from app.core.config import settings


def configure_logging() -> None:
    """Call once at application startup (in lifespan)."""
    log_level = logging.DEBUG if settings.DEBUG else logging.INFO
    log_format = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    date_format = "%Y-%m-%dT%H:%M:%S"

    logging.basicConfig(
        level=log_level,
        format=log_format,
        datefmt=date_format,
        stream=sys.stdout,
        force=True,
    )

    # Silence noisy third-party libraries
    for noisy in ("httpx", "httpcore", "google", "urllib3", "uvicorn.access"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Return a named logger. Call at module level: logger = get_logger(__name__)"""
    return logging.getLogger(name)
