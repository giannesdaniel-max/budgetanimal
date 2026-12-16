"""Presentation helpers that do not import the UI toolkit.

History groups by night. A night is the evening an expense counts toward.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime, time, timedelta, timezone, tzinfo

from budget_animal.models import Expense, format_clock_of_day, night_date_for

_WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_MONTHS = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)


def rounds_label(count: int) -> str:
    if count == 0:
        return "Nothing logged yet"
    if count == 1:
        return "1 round"
    return f"{count} rounds"


def format_clock(when: datetime, *, tz: tzinfo | None = None) -> str:
    """24-hour clock in ``tz``, or in the machine's local zone when omitted."""

    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    if tz is None:
        return when.astimezone().strftime("%H:%M")
    return when.astimezone(tz).strftime("%H:%M")


def night_heading(night: date, *, tonight: date) -> str:
    if night == tonight:
        return "Tonight"
    if night == tonight - timedelta(days=1):
        return "Last night"
    return f"{_WEEKDAYS[night.weekday()]} {night.day} {_MONTHS[night.month - 1]}"


def night_possessive(night: date, *, tonight: date) -> str:
    heading = night_heading(night, tonight=tonight)
    lowered = heading[0].lower() + heading[1:]
    return f"{lowered}'s"


def month_label(year: int, month: int) -> str:
    return f"{_MONTHS[month - 1]} {year}"


def logged_on_this_night(
    expense: Expense,
    *,
    night_end: time,
    tz: tzinfo,
) -> bool:
    """False when the round was written down on a different night than it counts for."""

    return night_date_for(expense.created_at, night_end, tz) == expense.night_date


def group_by_night(expenses: Sequence[Expense]) -> list[tuple[date, list[Expense]]]:
    """Group by ``night_date``. First-seen order is kept, and so is order inside a night."""

    groups: list[tuple[date, list[Expense]]] = []
    index: dict[date, list[Expense]] = {}
    for expense in expenses:
        bucket = index.get(expense.night_date)
        if bucket is None:
            bucket = []
            index[expense.night_date] = bucket
            groups.append((expense.night_date, bucket))
        bucket.append(expense)
    return groups


def format_night_end(value: time) -> str:
    return format_clock_of_day(value)
