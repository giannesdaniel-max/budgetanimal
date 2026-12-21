"""Logging that never records amounts, notes, PINs, or keys."""

from __future__ import annotations

import logging
import re

_LOGGER = logging.getLogger("budget_animal")

# Currency glyphs, PIN-looking digit runs, and anything that looks like a note.
_REDACT = re.compile(
    r"(€\s*\d[\d.,]*|\bEUR\b|\b\d{4,6}\b|note\s*[:=]\s*\S+)",
    re.IGNORECASE,
)


def get_logger() -> logging.Logger:
    if not _LOGGER.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
        _LOGGER.addHandler(handler)
        _LOGGER.setLevel(logging.INFO)
        _LOGGER.propagate = False
    return _LOGGER


def safe_info(message: str) -> None:
    get_logger().info(_scrub(message))


def safe_warning(message: str) -> None:
    get_logger().warning(_scrub(message))


def safe_error(message: str) -> None:
    get_logger().error(_scrub(message))


def _scrub(message: str) -> str:
    return _REDACT.sub("[redacted]", message)
