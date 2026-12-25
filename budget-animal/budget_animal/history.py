"""History filtering, totals, and pagination. No UI toolkit imports."""

from __future__ import annotations

from budget_animal.kinds import DAILY, NIGHT
from budget_animal.models import Expense, SpendingCategory

HISTORY_PAGE_SIZE = 20


def filter_history(
    expenses: list[Expense],
    categories: dict[str, SpendingCategory],
    *,
    query: str = "",
    kind: str = "all",
    category_id: str = "",
    year: int | None = None,
    month: int | None = None,
) -> list[Expense]:
    needle = query.strip().casefold()
    kept: list[Expense] = []
    for expense in expenses:
        category = categories.get(expense.category_id)
        expense_kind = category.kind if category is not None else DAILY
        name = category.name if category is not None else ""
        if kind in {NIGHT, DAILY} and expense_kind != kind:
            continue
        if category_id and expense.category_id != category_id:
            continue
        if year is not None and month is not None:
            if expense.night_date.year != year or expense.night_date.month != month:
                continue
        haystack = f"{expense.note} {name}".casefold()
        if needle and needle not in haystack:
            continue
        kept.append(expense)
    return kept


def history_total_cents(expenses: list[Expense]) -> int:
    return sum(expense.amount_cents for expense in expenses)


def paginate_history(expenses: list[Expense], *, limit: int) -> tuple[list[Expense], bool]:
    capped = max(limit, 0)
    return expenses[:capped], len(expenses) > capped


def months_in_history(expenses: list[Expense]) -> list[tuple[int, int]]:
    seen: list[tuple[int, int]] = []
    found: set[tuple[int, int]] = set()
    for expense in expenses:
        key = (expense.night_date.year, expense.night_date.month)
        if key in found:
            continue
        found.add(key)
        seen.append(key)
    return seen
