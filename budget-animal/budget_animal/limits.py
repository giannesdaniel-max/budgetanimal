"""How close a running total is to a limit the person set in advance.

80% is "near" and the full limit is "over". Comparisons stay in integers so
cent amounts do not drift.
"""

from __future__ import annotations

from enum import Enum


class LimitLevel(str, Enum):
    NONE = "none"
    OK = "ok"
    NEAR = "near"
    OVER = "over"


class LimitCrossing(str, Enum):
    """A single entry moved the total into a louder band."""

    NEAR = "near"
    OVER = "over"


def limit_level(spent_cents: int, limit_cents: int | None) -> LimitLevel:
    if limit_cents is None or limit_cents <= 0:
        return LimitLevel.NONE
    if spent_cents >= limit_cents:
        return LimitLevel.OVER
    if spent_cents * 10 >= limit_cents * 8:
        return LimitLevel.NEAR
    return LimitLevel.OK


def limit_crossing(
    before_cents: int,
    after_cents: int,
    limit_cents: int | None,
) -> LimitCrossing | None:
    """Warn when an entry arrives at 80% or goes over. Staying there is quiet."""

    before = limit_level(before_cents, limit_cents)
    after = limit_level(after_cents, limit_cents)
    if after == LimitLevel.OVER and before != LimitLevel.OVER:
        return LimitCrossing.OVER
    if after == LimitLevel.NEAR and before == LimitLevel.OK:
        return LimitCrossing.NEAR
    return None


def bar_fraction(spent_cents: int, limit_cents: int | None) -> float | None:
    """Fill amount for a progress bar, capped at full. None when there is no limit."""

    if limit_cents is None or limit_cents <= 0:
        return None
    return min(1.0, spent_cents / limit_cents)
