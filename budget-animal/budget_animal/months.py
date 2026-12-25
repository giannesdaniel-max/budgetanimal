"""Calendar-month helpers for Home browsing and comparisons."""

from __future__ import annotations

from datetime import date


def shift_month(year: int, month: int, delta: int) -> tuple[int, int]:
    """Move ``delta`` months from ``year``/``month``. ``delta`` may be negative."""

    index = year * 12 + (month - 1) + delta
    return index // 12, index % 12 + 1


def previous_month(year: int, month: int) -> tuple[int, int]:
    return shift_month(year, month, -1)


def month_key(year: int, month: int) -> str:
    return f"{year:04d}-{month:02d}"


def month_end(year: int, month: int) -> date:
    next_year, next_month = shift_month(year, month, 1)
    first_next = date(next_year, next_month, 1)
    return date.fromordinal(first_next.toordinal() - 1)
