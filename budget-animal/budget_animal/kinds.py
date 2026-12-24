"""Night-out versus everyday categories, and which date a new round lands on.

A night is no longer defined by an end hour. Before noon, a night category
defaults to yesterday's night. From noon on, it defaults to tonight. A daily
category defaults to today. The person can still pick another date.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone, tzinfo

NIGHT = "night"
DAILY = "daily"
NOON = time(12, 0)

# Built-in nightlife ids, plus words that mean a night out rather than a shop run.
_NIGHT_IDS = frozenset({"drinks", "entry", "taxi", "shots", "club"})
_NIGHT_WORDS = (
    "drink",
    "shot",
    "club",
    "entry",
    "ticket",
    "taxi",
    "cab",
    "bar",
    "cocktail",
    "wine",
    "beer",
    "nightlife",
    "door",
)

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


def infer_kind(category_id: str, name: str) -> str:
    """Night for nightlife names, daily for everything else. The person can change it."""

    if category_id.casefold() in _NIGHT_IDS:
        return NIGHT
    folded = f"{category_id} {name}".casefold()
    if any(word in folded for word in _NIGHT_WORDS):
        return NIGHT
    return DAILY


def local_now(now: datetime, tz: tzinfo) -> datetime:
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return now.astimezone(tz)


def default_entry_date(kind: str, now: datetime, tz: tzinfo) -> date:
    local = local_now(now, tz)
    if kind != NIGHT:
        return local.date()
    if local.time() < NOON:
        return local.date() - timedelta(days=1)
    return local.date()


def last_night_date(now: datetime, tz: tzinfo) -> date:
    """The evening before today's calendar date. Morning or evening, that is yesterday."""

    return local_now(now, tz).date() - timedelta(days=1)


def chip_label(kind: str, chosen: date, today: date, language: str = "en") -> str:
    greek = language == "el"
    if kind == NIGHT:
        if chosen == today:
            return "Απόψε" if greek else "Tonight"
        if chosen == today - timedelta(days=1):
            return "Χθες βράδυ" if greek else "Last night"
    else:
        if chosen == today:
            return "Σήμερα" if greek else "Today"
        if chosen == today - timedelta(days=1):
            return "Χθες" if greek else "Yesterday"
    weekdays = ("Δευ", "Τρι", "Τετ", "Πεμ", "Παρ", "Σαβ", "Κυρ") if greek else _WEEKDAYS
    months = (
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
    ) if greek else _MONTHS
    return f"{weekdays[chosen.weekday()]} {chosen.day} {months[chosen.month - 1]}"


def alternate_date(kind: str, chosen: date, today: date) -> date:
    """One tap flips the smart pair: tonight/last night, or today/yesterday."""

    if kind == NIGHT:
        return today - timedelta(days=1) if chosen == today else today
    return today - timedelta(days=1) if chosen == today else today
