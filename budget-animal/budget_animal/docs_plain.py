"""Turn the in-app legal Markdown into readable plain text."""

from __future__ import annotations

import re

_BOLD = re.compile(r"\*\*(.+?)\*\*")
_CODE = re.compile(r"`([^`]+)`")
_HEADING = re.compile(r"^#{1,6}\s*", re.MULTILINE)


def plain_doc(text: str) -> str:
    cleaned = _HEADING.sub("", text or "")
    cleaned = _BOLD.sub(r"\1", cleaned)
    cleaned = _CODE.sub(r"\1", cleaned)
    return cleaned.strip()
