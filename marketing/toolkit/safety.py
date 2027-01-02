"""Keep money amounts off night-recap slides and share-card mockups."""

from __future__ import annotations

import re

MONEY = re.compile(
    r"(€|\bEUR\b|\beuros?\b|\bευρώ\b|\d+[.,]\d{2})",
    re.IGNORECASE,
)

RECAP_KEYS = (
    "kicker",
    "headline",
    "title",
    "comment",
    "date",
    "footer",
    "counted_label",
)


def find_money(text: str) -> str | None:
    match = MONEY.search(text or "")
    return match.group(0) if match else None


def recap_texts(slide: dict) -> list[str]:
    lines: list[str] = []
    for key in RECAP_KEYS:
        value = slide.get(key)
        if value:
            lines.append(str(value))
    for item in slide.get("slices") or []:
        if isinstance(item, dict):
            lines.append(str(item.get("name") or ""))
            lines.append(f"{item.get('percent', '')}%")
        else:
            lines.append(str(item))
    for item in slide.get("counters") or []:
        if isinstance(item, dict):
            lines.append(str(item.get("name") or ""))
            lines.append(str(item.get("count") or ""))
        else:
            lines.append(str(item))
    return lines


def assert_recap_safe(slide: dict, *, where: str) -> None:
    for line in recap_texts(slide):
        hit = find_money(line)
        if hit:
            raise ValueError(
                f"{where}: night recap slides cannot include money ({hit!r} in {line!r})."
            )
