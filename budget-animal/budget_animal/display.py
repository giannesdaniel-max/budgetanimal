"""Presentation helpers that do not import the UI toolkit.

History groups by calendar day in the timezone of ``now``. Party-night windows
(18:00 to 06:00) arrive with the limits milestone.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime, timedelta, timezone, tzinfo

from budget_animal.models import Expense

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


def day_heading(day: date, *, today: date) -> str:
    if day == today:
        return "Today"
    if day == today - timedelta(days=1):
        return "Yesterday"
    return f"{_WEEKDAYS[day.weekday()]} {day.day} {_MONTHS[day.month - 1]}"


def group_by_local_day(
    expenses: Sequence[Expense],
    *,
    now: datetime,
) -> list[tuple[date, list[Expense]]]:
    """Group expenses by calendar date in ``now``'s timezone.

    Input order is preserved inside each day. Pass newest-first expenses to
    keep each day newest-first.
    """

    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")

    groups: list[tuple[date, list[Expense]]] = []
    index: dict[date, list[Expense]] = {}
    for expense in expenses:
        created = expense.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=now.tzinfo)
        day = created.astimezone(now.tzinfo).date()
        bucket = index.get(day)
        if bucket is None:
            bucket = []
            index[day] = bucket
            groups.append((day, bucket))
        bucket.append(expense)
    return groups
