"""Find the previous drink and log it again with the current time.

A drink is an expense in an active drinks-like category. Taxi, entry, and
food do not count. Repeating goes through the ledger so night and month
limit warnings still fire.
"""

from __future__ import annotations

from datetime import date, datetime, timezone

from budget_animal.ledger import Ledger, LogResult
from budget_animal.models import Expense, SpendingCategory

_DRINK_IDS = frozenset({"drinks", "shots"})
_DRINK_WORDS = (
    "drink",
    "beer",
    "wine",
    "cocktail",
    "shot",
    "ποτό",
    "ποτα",
    "μπύρα",
    "μπυρα",
    "κρασί",
    "κρασι",
    "κοκτέιλ",
    "κοκτειλ",
    "σφηνάκι",
    "σφηνακι",
)


def is_drink_category(category: SpendingCategory) -> bool:
    """True for the built-in drinks category and names that mean a drink."""

    if category.id.casefold() in _DRINK_IDS:
        return True
    folded = f"{category.id} {category.name}".casefold()
    return any(word in folded for word in _DRINK_WORDS)


def find_last_drink(
    expenses: list[Expense],
    categories: list[SpendingCategory],
) -> Expense | None:
    """The most recently typed drink whose category is still active."""

    active = {category.id: category for category in categories if not category.archived}
    drinks = [
        expense
        for expense in expenses
        if expense.category_id in active and is_drink_category(active[expense.category_id])
    ]
    if not drinks:
        return None
    return max(drinks, key=lambda expense: (expense.created_at, expense.id))


async def repeat_last_drink(
    ledger: Ledger,
    *,
    now: datetime | None = None,
    night_date: date | None = None,
) -> LogResult | None:
    """Log the previous drink again. None when there is nothing to repeat."""

    previous = find_last_drink(await ledger.expenses(), await ledger.categories())
    if previous is None:
        return None
    moment = now or datetime.now(timezone.utc)
    return await ledger.log(
        category_id=previous.category_id,
        amount_cents=previous.amount_cents,
        note=previous.note,
        created_at=moment,
        night_date=night_date,
        now=moment,
    )
