"""Use cases the screens call. Storage stays behind :class:`ExpenseRepository`."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from budget_animal.models import CATEGORIES, Category, Expense, new_expense
from budget_animal.repository import ExpenseRepository


class Ledger:
    def __init__(self, repository: ExpenseRepository) -> None:
        self._repository = repository

    async def log(
        self,
        *,
        category: Category,
        amount_cents: int,
        note: str = "",
        created_at: datetime | None = None,
        expense_id: str | None = None,
    ) -> Expense:
        """Validate, then persist. An invalid draft never reaches the store."""

        expense = new_expense(
            amount_cents=amount_cents,
            category=category,
            note=note,
            created_at=created_at,
            expense_id=expense_id,
        )
        await self._repository.add_expense(expense)
        return expense

    async def delete(self, expense_id: str) -> Expense | None:
        """Remove an expense and return it so the UI can offer undo."""

        match = next(
            (item for item in await self._repository.list_expenses() if item.id == expense_id),
            None,
        )
        if match is None:
            return None
        removed = await self._repository.delete_expense(expense_id)
        if not removed:
            return None
        return match

    async def restore(self, expense: Expense) -> None:
        """Put back an expense that was just removed, keeping its original id."""

        await self._repository.add_expense(expense)

    async def expenses(self) -> list[Expense]:
        return await self._repository.list_expenses()

    async def total_cents(self) -> int:
        return sum_cents(await self.expenses())

    async def totals_by_category(self) -> dict[Category, int]:
        return sum_by_category(await self.expenses())


def sum_cents(expenses: Sequence[Expense]) -> int:
    return sum(expense.amount_cents for expense in expenses)


def sum_by_category(expenses: Sequence[Expense]) -> dict[Category, int]:
    totals = {category: 0 for category in CATEGORIES}
    for expense in expenses:
        totals[expense.category] += expense.amount_cents
    return totals
