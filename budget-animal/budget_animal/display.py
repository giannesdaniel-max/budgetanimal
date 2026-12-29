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


def rounds_label(count: int, language: str = "en") -> str:
    if language == "el":
        if count == 0:
            return "Καμία καταχώριση ακόμα"
        if count == 1:
            return "1 καταχώριση"
        return f"{count} καταχωρίσεις"
    if count == 0:
        return "Nothing logged yet"
    if count == 1:
        return "1 expense"
    return f"{count} expenses"


def format_clock(when: datetime, *, tz: tzinfo | None = None) -> str:
    """24-hour clock in ``tz``, or in the machine's local zone when omitted."""

    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    if tz is None:
        return when.astimezone().strftime("%H:%M")
    return when.astimezone(tz).strftime("%H:%M")


_WEEKDAYS_EL = ("Δευ", "Τρι", "Τετ", "Πεμ", "Παρ", "Σαβ", "Κυρ")
_MONTHS_EL = (
    "Ιαν",
    "Φεβ",
    "Μαρ",
    "Απρ",
    "Μαϊ",
    "Ιουν",
    "Ιουλ",
    "Αυγ",
    "Σεπ",
    "Οκτ",
    "Νοε",
    "Δεκ",
)


def night_heading(night: date, *, tonight: date, language: str = "en") -> str:
    if language == "el":
        if night == tonight:
            return "Απόψε"
        if night == tonight - timedelta(days=1):
            return "Χθες βράδυ"
        return f"{_WEEKDAYS_EL[night.weekday()]} {night.day} {_MONTHS_EL[night.month - 1]}"
    if night == tonight:
        return "Tonight"
    if night == tonight - timedelta(days=1):
        return "Last night"
    return f"{_WEEKDAYS[night.weekday()]} {night.day} {_MONTHS[night.month - 1]}"


def night_possessive(night: date, *, tonight: date, language: str = "en") -> str:
    heading = night_heading(night, tonight=tonight, language=language)
    if language == "el":
        return heading
    lowered = heading[0].lower() + heading[1:]
    return f"{lowered}'s"


def month_label(year: int, month: int, language: str = "en") -> str:
    months = _MONTHS_EL if language == "el" else _MONTHS
    return f"{months[month - 1]} {year}"


def story_date_label(night: date, language: str = "en") -> str:
    """Share-card date. Greek uses Greek month abbreviations, not the OS locale."""

    months = _MONTHS_EL if language == "el" else _MONTHS
    return f"{night.day:02d} {months[night.month - 1]} {night.year}".upper()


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
