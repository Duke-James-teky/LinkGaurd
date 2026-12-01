"""Structured logging setup."""
from __future__ import annotations

import logging
from logging.config import dictConfig

from app.core.config import settings

_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "format": "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "default",
            "stream": "ext://sys.stdout",
        }
    },
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {
        "uvicorn.error": {"level": "INFO", "handlers": ["console"], "propagate": False},
        "uvicorn.access": {"level": "INFO", "handlers": ["console"], "propagate": False},
        "httpx": {"level": "WARNING", "handlers": ["console"], "propagate": False},
        "httpcore": {"level": "WARNING", "handlers": ["console"], "propagate": False},
    },
}


def configure_logging() -> None:
    dictConfig(_CONFIG)
    if settings.debug:
        logging.getLogger().setLevel(logging.DEBUG)
    logging.getLogger(__name__).info(
        "Logging configured (environment=%s)", settings.environment
    )


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
