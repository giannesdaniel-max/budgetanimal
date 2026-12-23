"""Monthly pacing: spend versus a linear day-of-month budget."""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date

from budget_animal.limits import LimitLevel, limit_level


@dataclass(frozen=True, slots=True)
class PaceSnapshot:
    day: int
    days_in_month: int
    remaining_days: int
    spent_cents: int
    limit_cents: int | None
    expected_cents: int | None
    remaining_cents: int | None
    daily_allowance_cents: int | None
    level: LimitLevel
    pace_level: LimitLevel


def month_pace(
    *,
    today: date,
    spent_cents: int,
    limit_cents: int | None,
) -> PaceSnapshot:
    """Compare actual month spend with a straight line through the month limit."""

    days = calendar.monthrange(today.year, today.month)[1]
    day = min(max(today.day, 1), days)
    remaining_days = max(days - day + 1, 1)
    expected = None if limit_cents is None else (limit_cents * day) // days
    remaining = None if limit_cents is None else limit_cents - spent_cents
    allowance = None
    if remaining is not None:
        allowance = remaining // remaining_days if remaining > 0 else 0

    limit_band = limit_level(spent_cents, limit_cents)
    if limit_cents is None or expected is None:
        pace_band = LimitLevel.NONE
    elif spent_cents > limit_cents:
        pace_band = LimitLevel.OVER
    elif spent_cents > expected:
        pace_band = LimitLevel.NEAR
    else:
        pace_band = LimitLevel.OK

    return PaceSnapshot(
        day=day,
        days_in_month=days,
        remaining_days=remaining_days,
        spent_cents=spent_cents,
        limit_cents=limit_cents,
        expected_cents=expected,
        remaining_cents=remaining,
        daily_allowance_cents=allowance,
        level=limit_band,
        pace_level=pace_band,
    )


def category_share(cents: int, month_total: int) -> int:
    if month_total <= 0 or cents <= 0:
        return 0
    return round(100 * cents / month_total)
