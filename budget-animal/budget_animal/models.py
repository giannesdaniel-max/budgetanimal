"""Expense domain types.

Money is stored as integer euro cents so totals cannot drift. The UI and the
future Supabase store both speak this model.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

# A single night out can be expensive, but a six-figure typo should not stick.
MAX_AMOUNT_CENTS = 999_999
MAX_NOTE_LENGTH = 140

_AMOUNT_RE = re.compile(r"\d+(?:\.\d*)?|\.\d+")


class Category(str, Enum):
    """What the money was for. Values are stable storage keys."""

    DRINKS = "drinks"
    ENTRY = "entry"
    TAXI = "taxi"
    FOOD = "food"
    OTHER = "other"


# Grid order on the quick-entry screen.
CATEGORIES: tuple[Category, ...] = (
    Category.DRINKS,
    Category.ENTRY,
    Category.TAXI,
    Category.FOOD,
    Category.OTHER,
)

CATEGORY_LABELS: dict[Category, str] = {
    Category.DRINKS: "Drinks",
    Category.ENTRY: "Entry",
    Category.TAXI: "Taxi",
    Category.FOOD: "Food",
    Category.OTHER: "Other",
}

# One-tap amounts, in whole euros. The common bar, door, and taxi prices.
QUICK_AMOUNT_EUROS: tuple[int, ...] = (5, 10, 15, 20, 30, 50)


class ExpenseError(ValueError):
    """An expense draft cannot be logged."""


@dataclass(frozen=True, slots=True)
class Expense:
    """One logged round. ``created_at`` is always timezone-aware UTC."""

    id: str
    amount_cents: int
    category: Category
    note: str
    created_at: datetime

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "amount_cents": self.amount_cents,
            "category": self.category.value,
            "note": self.note,
            "created_at": _format_utc(self.created_at),
        }


def new_expense(
    *,
    amount_cents: int,
    category: Category,
    note: str = "",
    created_at: datetime | None = None,
    expense_id: str | None = None,
) -> Expense:
    """Build a valid expense or raise :class:`ExpenseError`."""

    if isinstance(amount_cents, bool) or not isinstance(amount_cents, int):
        raise ExpenseError("Amount must be a whole number of cents.")
    if amount_cents <= 0:
        raise ExpenseError("Amount must be greater than zero.")
    if amount_cents > MAX_AMOUNT_CENTS:
        raise ExpenseError("Amount is too large.")
    if not isinstance(category, Category):
        raise ExpenseError("Pick a category.")

    cleaned_note = note.strip()
    if len(cleaned_note) > MAX_NOTE_LENGTH:
        raise ExpenseError(f"Note must be {MAX_NOTE_LENGTH} characters or fewer.")

    expense_key = (expense_id or str(uuid4())).strip()
    if not expense_key:
        raise ExpenseError("Expense id is missing.")

    when = datetime.now(timezone.utc) if created_at is None else created_at
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    else:
        when = when.astimezone(timezone.utc)

    return Expense(
        id=expense_key,
        amount_cents=amount_cents,
        category=category,
        note=cleaned_note,
        created_at=when,
    )


def expense_from_mapping(data: object) -> Expense:
    """Parse one stored expense. Raises :class:`ExpenseError` when it is unusable."""

    if not isinstance(data, dict):
        raise ExpenseError("Expense entry is not an object.")

    raw_id = data.get("id")
    raw_amount = data.get("amount_cents")
    raw_category = data.get("category")
    raw_note = data.get("note", "")
    raw_when = data.get("created_at")

    if not isinstance(raw_id, str) or not raw_id.strip():
        raise ExpenseError("Expense id is missing.")
    if isinstance(raw_amount, bool) or not isinstance(raw_amount, int):
        raise ExpenseError("amount_cents must be an integer number of cents.")
    if not isinstance(raw_category, str):
        raise ExpenseError("Category is missing.")
    try:
        category = Category(raw_category)
    except ValueError as exc:
        raise ExpenseError(f"Unknown category {raw_category!r}.") from exc
    if not isinstance(raw_note, str):
        raise ExpenseError("Note must be text.")
    if not isinstance(raw_when, str):
        raise ExpenseError("created_at is missing.")

    return new_expense(
        amount_cents=raw_amount,
        category=category,
        note=raw_note,
        created_at=_parse_utc(raw_when),
        expense_id=raw_id,
    )


def parse_amount_to_cents(raw: str) -> int:
    """Parse a euro amount typed by a person.

    Accepts ``12``, ``12.50``, ``12,50``, and an optional leading ``€``.
    A comma and a dot are both a decimal mark. At most two decimal places.
    """

    text = raw.strip().replace("€", "").strip()
    if not text:
        raise ExpenseError("Enter an amount.")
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
    if cents > MAX_AMOUNT_CENTS:
        raise ExpenseError("Amount is too large.")
    return cents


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
