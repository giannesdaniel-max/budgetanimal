"""Expense domain types.

Money is stored as integer euro cents so totals cannot drift. Categories are
records the person can edit. A night is the evening a round counts toward,
not the clock time it was typed in.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone, tzinfo
from uuid import uuid4

from budget_animal.errors import ExpenseError
from budget_animal.kinds import DAILY, NIGHT, infer_kind
from budget_animal.sanitize import (
    MAX_COUNTER_COUNT,
    reject_non_finite,
    sanitize_optional_text,
    sanitize_text,
    validate_record_id,
)
from budget_animal.theme import CANONICAL_SWATCHES, canonical_category_color

# A single night out can be expensive, but a six-figure typo should not stick.
MAX_AMOUNT_CENTS = 999_999
MAX_LIMIT_CENTS = 10_000_000
MAX_NOTE_LENGTH = 140
MAX_CATEGORY_NAME = 24
MAX_EMOJI_LENGTH = 8

# Kept only so a version 1 file can be placed on a night when it is opened.
DEFAULT_NIGHT_END = time(6, 0)

_AMOUNT_RE = re.compile(r"\d+(?:\.\d*)?|\.\d+")
_COLOR_RE = re.compile(r"#[0-9A-Fa-f]{6}")
_CLOCK_RE = re.compile(r"(\d{1,2}):(\d{2})")

# One-tap amounts, in whole euros. The common bar, door, and taxi prices.
QUICK_AMOUNT_EUROS: tuple[int, ...] = (5, 8, 10, 15, 20)


@dataclass(frozen=True, slots=True)
class SpendingCategory:
    """A category the person can rename, recolor, reorder, or archive."""

    id: str
    name: str
    emoji: str
    color: str
    position: int
    kind: str = NIGHT
    archived: bool = False
    month_limit_cents: int | None = None
    updated_at: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "name": self.name,
            "emoji": self.emoji,
            "color": self.color,
            "position": self.position,
            "kind": self.kind,
            "archived": self.archived,
            "month_limit_cents": self.month_limit_cents,
            "updated_at": self.updated_at or utc_now_iso(),
        }


def default_categories() -> list[SpendingCategory]:
    """The original five, with stable ids so older expenses still match."""

    return [
        SpendingCategory("drinks", "Drinks", "🍸", CANONICAL_SWATCHES[0], 0, NIGHT),
        SpendingCategory("entry", "Entry", "🎟️", CANONICAL_SWATCHES[1], 1, NIGHT),
        SpendingCategory("taxi", "Taxi", "🚕", CANONICAL_SWATCHES[2], 2, NIGHT),
        SpendingCategory("food", "Food", "🍔", CANONICAL_SWATCHES[3], 3, DAILY),
        SpendingCategory("other", "Other", "⚡", CANONICAL_SWATCHES[4], 4, DAILY),
    ]


def new_category(
    *,
    name: str,
    emoji: str,
    color: str,
    position: int,
    category_id: str | None = None,
    kind: str | None = None,
    archived: bool = False,
    month_limit_cents: int | None = None,
    updated_at: str | None = None,
) -> SpendingCategory:
    cleaned = sanitize_text(name, max_length=MAX_CATEGORY_NAME, empty_error="Give the category a short name.")
    icon = emoji.strip()
    if not icon or len(icon) > MAX_EMOJI_LENGTH:
        raise ExpenseError("Add an emoji.")
    if _COLOR_RE.fullmatch(color) is None:
        raise ExpenseError("Pick a color.")
    color = canonical_category_color(color)
    if isinstance(position, bool) or not isinstance(position, int) or position < 0:
        raise ExpenseError("Category order is invalid.")
    key = validate_record_id(category_id or str(uuid4()), empty_error="Category id is missing.")
    resolved = kind or infer_kind(key, cleaned)
    if resolved not in {NIGHT, DAILY}:
        raise ExpenseError("Pick night or daily.")
    limit = None if month_limit_cents is None else _optional_limit(month_limit_cents, "Category limit")
    return SpendingCategory(
        id=key,
        name=cleaned,
        emoji=icon,
        color=color.upper() if color[0] == "#" else color,
        position=position,
        kind=resolved,
        archived=archived,
        month_limit_cents=limit,
        updated_at=updated_at or utc_now_iso(),
    )


def category_from_mapping(data: object) -> SpendingCategory:
    if not isinstance(data, dict):
        raise ExpenseError("Category entry is not an object.")
    try:
        return new_category(
            name=str(data["name"]) if "name" in data else "",
            emoji=str(data["emoji"]) if "emoji" in data else "",
            color=str(data["color"]) if "color" in data else "",
            position=data["position"],
            category_id=str(data["id"]) if "id" in data else "",
            kind=str(data["kind"]) if data.get("kind") else None,
            archived=bool(data.get("archived", False)),
            month_limit_cents=data.get("month_limit_cents"),
            updated_at=str(data["updated_at"]) if data.get("updated_at") else None,
        )
    except (KeyError, TypeError) as exc:
        raise ExpenseError("Category entry is incomplete.") from exc


@dataclass(frozen=True, slots=True)
class Settings:
    """Limits and the few switches that are not a category or a round.

    ``night_end`` from older files is ignored. A night is a date the person
    picks, not an hour the clock crosses.
    """

    night_limit_cents: int | None
    month_limit_cents: int | None
    comment_language: str = "en"
    notifications_enabled: bool = True
    counters_enabled: bool = False
    counters_consented: bool = False
    consent_timestamp: str | None = None
    encryption_enabled: bool = False
    onboarding_completed: bool = False
    updated_at: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "night_limit_cents": self.night_limit_cents,
            "month_limit_cents": self.month_limit_cents,
            "comment_language": self.comment_language,
            "notifications_enabled": self.notifications_enabled,
            "counters_enabled": self.counters_enabled,
            "counters_consented": self.counters_consented,
            "consent_timestamp": self.consent_timestamp,
            "encryption_enabled": self.encryption_enabled,
            "onboarding_completed": self.onboarding_completed,
            "updated_at": self.updated_at or utc_now_iso(),
        }


def default_settings() -> Settings:
    return Settings(night_limit_cents=None, month_limit_cents=None)


def settings_from_mapping(data: object) -> Settings:
    if data is None:
        return default_settings()
    if not isinstance(data, dict):
        raise ExpenseError("Settings are not an object.")
    language = str(data.get("comment_language", "en"))
    if language not in {"en", "el"}:
        language = "en"
    return Settings(
        night_limit_cents=_optional_limit(data.get("night_limit_cents"), "Night limit"),
        month_limit_cents=_optional_limit(data.get("month_limit_cents"), "Month limit"),
        comment_language=language,
        notifications_enabled=bool(data.get("notifications_enabled", True)),
        counters_enabled=bool(data.get("counters_enabled", False)),
        counters_consented=bool(data.get("counters_consented", False)),
        consent_timestamp=_optional_iso(data.get("consent_timestamp")),
        encryption_enabled=bool(data.get("encryption_enabled", False)),
        onboarding_completed=bool(data.get("onboarding_completed", False)),
        updated_at=_optional_iso(data.get("updated_at")),
    )


@dataclass(frozen=True, slots=True)
class CounterType:
    """An optional +1 the person defined. Off until they consent."""

    id: str
    name: str
    emoji: str
    position: int
    updated_at: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "name": self.name,
            "emoji": self.emoji,
            "position": self.position,
            "updated_at": self.updated_at or utc_now_iso(),
        }


def new_counter_type(
    *,
    name: str,
    emoji: str,
    position: int,
    counter_id: str | None = None,
) -> CounterType:
    cleaned = sanitize_text(name, max_length=MAX_CATEGORY_NAME, empty_error="Give the counter a short name.")
    icon = emoji.strip()
    if not icon or len(icon) > MAX_EMOJI_LENGTH:
        raise ExpenseError("Add an emoji.")
    key = validate_record_id(counter_id or str(uuid4()), empty_error="Counter id is missing.")
    return CounterType(id=key, name=cleaned, emoji=icon, position=position, updated_at=utc_now_iso())


def counter_type_from_mapping(data: object) -> CounterType:
    if not isinstance(data, dict):
        raise ExpenseError("Counter entry is not an object.")
    try:
        return new_counter_type(
            name=str(data.get("name", "")),
            emoji=str(data.get("emoji", "")),
            position=data["position"],
            counter_id=str(data.get("id", "")),
        )
    except (KeyError, TypeError) as exc:
        raise ExpenseError("Counter entry is incomplete.") from exc


@dataclass(frozen=True, slots=True)
class CounterEntry:
    """How many taps of one counter landed on one night."""

    id: str
    counter_id: str
    night: date
    count: int
    updated_at: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "counter_id": self.counter_id,
            "night_date": self.night.isoformat(),
            "count": self.count,
            "updated_at": self.updated_at or utc_now_iso(),
        }


def counter_entry_from_mapping(data: object) -> CounterEntry:
    if not isinstance(data, dict):
        raise ExpenseError("Counter log is not an object.")
    try:
        count = data["count"]
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ExpenseError("Counter count is invalid.")
        if count > MAX_COUNTER_COUNT:
            raise ExpenseError("Counter count is too large.")
        return CounterEntry(
            id=validate_record_id(str(data["id"])),
            counter_id=validate_record_id(str(data["counter_id"])),
            night=date.fromisoformat(str(data["night_date"])),
            count=count,
            updated_at=_optional_iso(data.get("updated_at")),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ExpenseError("Counter log is incomplete.") from exc


@dataclass(frozen=True, slots=True)
class NightPlan:
    """A limit that replaces the default for one night only."""

    night: date
    limit_cents: int
    id: str = ""
    updated_at: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id or f"plan-{self.night.isoformat()}",
            "night_date": self.night.isoformat(),
            "limit_cents": self.limit_cents,
            "updated_at": self.updated_at or utc_now_iso(),
        }


@dataclass(frozen=True, slots=True)
class RecurringExpense:
    """A fixed monthly cost the person can log with one tap."""

    id: str
    name: str
    amount_cents: int
    category_id: str
    note: str = ""
    last_logged_month: str | None = None
    updated_at: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "name": self.name,
            "amount_cents": self.amount_cents,
            "category_id": self.category_id,
            "note": self.note,
            "last_logged_month": self.last_logged_month,
            "updated_at": self.updated_at or utc_now_iso(),
        }


def new_recurring_expense(
    *,
    name: str,
    amount_cents: int,
    category_id: str,
    note: str = "",
    recurring_id: str | None = None,
    last_logged_month: str | None = None,
    updated_at: str | None = None,
) -> RecurringExpense:
    cleaned = sanitize_text(name, max_length=MAX_CATEGORY_NAME, empty_error="Give the recurring expense a short name.")
    if isinstance(amount_cents, bool) or not isinstance(amount_cents, int):
        raise ExpenseError("Amount must be a whole number of cents.")
    if amount_cents <= 0:
        raise ExpenseError("Amount must be greater than zero.")
    if amount_cents > MAX_AMOUNT_CENTS:
        raise ExpenseError("Amount is too large.")
    if not isinstance(category_id, str) or not category_id.strip():
        raise ExpenseError("Pick a category.")
    category_key = validate_record_id(category_id, empty_error="Pick a category.")
    key = validate_record_id(
        recurring_id or str(uuid4()), empty_error="Recurring expense id is missing."
    )
    month = None
    if last_logged_month:
        text = str(last_logged_month).strip()
        if len(text) != 7 or text[4] != "-":
            raise ExpenseError("Logged month is invalid.")
        try:
            date.fromisoformat(f"{text}-01")
        except ValueError as exc:
            raise ExpenseError("Logged month is invalid.") from exc
        month = text
    return RecurringExpense(
        id=key,
        name=cleaned,
        amount_cents=amount_cents,
        category_id=category_key,
        note=sanitize_optional_text(note, max_length=MAX_NOTE_LENGTH),
        last_logged_month=month,
        updated_at=updated_at or utc_now_iso(),
    )


def recurring_from_mapping(data: object) -> RecurringExpense:
    if not isinstance(data, dict):
        raise ExpenseError("Recurring expense is not an object.")
    try:
        return new_recurring_expense(
            name=str(data.get("name", "")),
            amount_cents=data["amount_cents"],
            category_id=str(data.get("category_id", "")),
            note=str(data.get("note", "")),
            recurring_id=str(data.get("id", "")),
            last_logged_month=str(data["last_logged_month"]) if data.get("last_logged_month") else None,
            updated_at=str(data["updated_at"]) if data.get("updated_at") else None,
        )
    except (KeyError, TypeError) as exc:
        raise ExpenseError("Recurring expense is incomplete.") from exc


def night_plan_from_mapping(data: object) -> NightPlan:
    if not isinstance(data, dict):
        raise ExpenseError("Night plan is not an object.")
    try:
        night = date.fromisoformat(str(data["night_date"]))
    except (KeyError, ValueError) as exc:
        raise ExpenseError("Night plan date is invalid.") from exc
    limit = _optional_limit(data.get("limit_cents"), "Night plan")
    if limit is None:
        raise ExpenseError("Night plan needs an amount.")
    plan_id = validate_record_id(str(data.get("id") or f"plan-{night.isoformat()}"))
    return NightPlan(
        night=night,
        limit_cents=limit,
        id=plan_id,
        updated_at=_optional_iso(data.get("updated_at")),
    )


@dataclass(frozen=True, slots=True)
class Expense:
    """One logged round.

    ``created_at`` is when it was written down, in UTC. ``night_date`` is the
    evening it counts toward. A 02:00 round can belong to the previous date.
    """

    id: str
    amount_cents: int
    category_id: str
    note: str
    created_at: datetime
    night_date: date
    updated_at: datetime | None = None

    def to_dict(self) -> dict[str, object]:
        stamped = self.updated_at or self.created_at
        return {
            "id": self.id,
            "amount_cents": self.amount_cents,
            "category_id": self.category_id,
            "note": self.note,
            "created_at": _format_utc(self.created_at),
            "updated_at": _format_utc(stamped),
            "night_date": self.night_date.isoformat(),
        }


def night_date_for(when: datetime, night_end: time, tz: tzinfo) -> date:
    """Evening a timestamp belongs to.

    Times before ``night_end`` belong to the previous calendar date. 06:00
    itself belongs to the new date.
    """

    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    local = when.astimezone(tz)
    if local.time() < night_end:
        return local.date() - timedelta(days=1)
    return local.date()


def new_expense(
    *,
    amount_cents: int,
    category_id: str,
    note: str = "",
    created_at: datetime | None = None,
    night_date: date | None = None,
    night_end: time = DEFAULT_NIGHT_END,
    tz: tzinfo | None = None,
    expense_id: str | None = None,
    updated_at: datetime | None = None,
) -> Expense:
    """Build a valid expense or raise :class:`ExpenseError`."""

    if isinstance(amount_cents, bool) or not isinstance(amount_cents, int):
        raise ExpenseError("Amount must be a whole number of cents.")
    if amount_cents <= 0:
        raise ExpenseError("Amount must be greater than zero.")
    if amount_cents > MAX_AMOUNT_CENTS:
        raise ExpenseError("Amount is too large.")
    if not isinstance(category_id, str) or not category_id.strip():
        raise ExpenseError("Pick a category.")
    category_key = validate_record_id(category_id, empty_error="Pick a category.")

    cleaned_note = sanitize_optional_text(note, max_length=MAX_NOTE_LENGTH)

    expense_key = validate_record_id(expense_id or str(uuid4()), empty_error="Expense id is missing.")

    when = datetime.now(timezone.utc) if created_at is None else created_at
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    else:
        when = when.astimezone(timezone.utc)

    zone = tz or timezone.utc
    evening = night_date if night_date is not None else night_date_for(when, night_end, zone)
    if not isinstance(evening, date):
        raise ExpenseError("Night date is invalid.")

    stamped = updated_at or when
    if stamped.tzinfo is None:
        stamped = stamped.replace(tzinfo=timezone.utc)
    else:
        stamped = stamped.astimezone(timezone.utc)

    return Expense(
        id=expense_key,
        amount_cents=amount_cents,
        category_id=category_key,
        note=cleaned_note,
        created_at=when,
        night_date=evening,
        updated_at=stamped,
    )


def expense_from_mapping(data: object) -> Expense:
    """Parse one stored expense. Raises :class:`ExpenseError` when it is unusable."""

    if not isinstance(data, dict):
        raise ExpenseError("Expense entry is not an object.")

    raw_id = data.get("id")
    raw_amount = data.get("amount_cents")
    raw_category = data.get("category_id", data.get("category"))
    raw_note = data.get("note", "")
    raw_when = data.get("created_at")
    raw_updated = data.get("updated_at")
    raw_night = data.get("night_date")

    if not isinstance(raw_id, str) or not raw_id.strip():
        raise ExpenseError("Expense id is missing.")
    if isinstance(raw_amount, bool) or not isinstance(raw_amount, int):
        raise ExpenseError("amount_cents must be an integer number of cents.")
    if not isinstance(raw_category, str) or not raw_category.strip():
        raise ExpenseError("Category is missing.")
    if not isinstance(raw_note, str):
        raise ExpenseError("Note must be text.")
    if not isinstance(raw_when, str):
        raise ExpenseError("created_at is missing.")
    if not isinstance(raw_night, str):
        raise ExpenseError("night_date is missing.")
    try:
        evening = date.fromisoformat(raw_night)
    except ValueError as exc:
        raise ExpenseError("night_date is invalid.") from exc

    return new_expense(
        amount_cents=raw_amount,
        category_id=raw_category,
        note=raw_note,
        created_at=_parse_utc(raw_when),
        night_date=evening,
        expense_id=raw_id,
        updated_at=_parse_utc(raw_updated) if isinstance(raw_updated, str) and raw_updated.strip() else None,
    )


def parse_amount_to_cents(raw: str) -> int:
    """Parse a euro amount typed by a person.

    Accepts ``12``, ``12.50``, ``12,50``, and an optional leading ``€``.
    A comma and a dot are both a decimal mark. At most two decimal places.
    """

    return _parse_money(raw, MAX_AMOUNT_CENTS, empty="Enter an amount.")


def parse_limit_to_cents(raw: str) -> int | None:
    """Parse a limit. A blank field means the limit is off."""

    if raw.strip().replace("€", "").strip() == "":
        return None
    return _parse_money(raw, MAX_LIMIT_CENTS, empty="Enter an amount.")


def parse_clock(raw: str) -> time:
    """Parse ``6:00`` or ``06:00`` as a local time of day."""

    match = _CLOCK_RE.fullmatch(raw.strip())
    if match is None:
        raise ExpenseError("Use a time like 06:00.")
    hour = int(match.group(1))
    minute = int(match.group(2))
    if hour > 23 or minute > 59:
        raise ExpenseError("Use a time like 06:00.")
    return time(hour, minute)


def parse_iso_date(raw: str) -> date:
    try:
        return date.fromisoformat(raw.strip())
    except ValueError as exc:
        raise ExpenseError("Use a date like 2026-12-13.") from exc


def format_eur(cents: int) -> str:
    """Format cents as euros. Whole amounts omit the decimals: ``€10``."""

    if isinstance(cents, bool) or not isinstance(cents, int):
        raise ExpenseError("Amount must be a whole number of cents.")
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    euros, remainder = divmod(cents, 100)
    if remainder == 0:
        return f"{sign}€{euros}"
    return f"{sign}€{euros}.{remainder:02d}"


def format_clock_of_day(value: time) -> str:
    return f"{value.hour:02d}:{value.minute:02d}"


def _parse_money(raw: str, ceiling: int, *, empty: str) -> int:
    reject_non_finite(raw)
    text = raw.strip().replace("€", "").strip()
    if not text:
        raise ExpenseError(empty)
    if any(character.isspace() for character in text):
        raise ExpenseError("Enter an amount like 12.50.")
    if text.count(",") + text.count(".") > 1:
        raise ExpenseError("Enter an amount like 12.50.")
    if text.startswith("+"):
        text = text[1:]
    if text.startswith("-"):
        raise ExpenseError("Amount must be greater than zero.")

    normalized = text.replace(",", ".")
    if _AMOUNT_RE.fullmatch(normalized) is None:
        raise ExpenseError("Enter an amount like 12.50.")

    whole, _, fraction = normalized.partition(".")
    if len(fraction) > 2:
        raise ExpenseError("Use at most two decimal places.")
    fraction = (fraction + "00")[:2]
    if whole == "":
        whole = "0"

    cents = int(whole) * 100 + int(fraction)
    if cents <= 0:
        raise ExpenseError("Amount must be greater than zero.")
    if cents > ceiling:
        raise ExpenseError("Amount is too large.")
    return cents


def _optional_limit(value: object, label: str) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ExpenseError(f"{label} must be a whole number of cents.")
    if value <= 0 or value > MAX_LIMIT_CENTS:
        raise ExpenseError(f"{label} is out of range.")
    return value


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _optional_iso(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _format_utc(when: datetime) -> str:
    return when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _parse_utc(value: str) -> datetime:
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise ExpenseError("created_at is not a timestamp.") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)
