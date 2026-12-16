import asyncio
from datetime import datetime, timezone

import pytest

from budget_animal.ledger import Ledger
from budget_animal.models import Category, ExpenseError
from budget_animal.repository import InMemoryExpenseRepository


def _run(coro):
    return asyncio.run(coro)


def test_log_total_delete_and_restore():
    async def scenario() -> None:
        ledger = Ledger(InMemoryExpenseRepository())
        drink = await ledger.log(
            category=Category.DRINKS,
            amount_cents=10_00,
            note="  round of shots  ",
            created_at=datetime(2026, 6, 15, 23, 0, tzinfo=timezone.utc),
            expense_id="shots",
        )
        await ledger.log(
            category=Category.TAXI,
            amount_cents=15_00,
            created_at=datetime(2026, 6, 15, 23, 40, tzinfo=timezone.utc),
            expense_id="ride",
        )

        assert drink.note == "round of shots"
        assert await ledger.total_cents() == 25_00
        assert [item.id for item in await ledger.expenses()] == ["ride", "shots"]
        totals = await ledger.totals_by_category()
        assert totals[Category.DRINKS] == 10_00
        assert totals[Category.TAXI] == 15_00
        assert totals[Category.FOOD] == 0

        removed = await ledger.delete("shots")
        assert removed is not None
        assert removed.id == "shots"
        assert await ledger.total_cents() == 15_00

        await ledger.restore(removed)
        assert [item.id for item in await ledger.expenses()] == ["ride", "shots"]
        assert await ledger.delete("missing") is None

    _run(scenario())


def test_invalid_draft_is_not_stored():
    async def scenario() -> None:
        ledger = Ledger(InMemoryExpenseRepository())
        with pytest.raises(ExpenseError):
            await ledger.log(category=Category.FOOD, amount_cents=0, expense_id="nope")
        with pytest.raises(ExpenseError):
            await ledger.log(
                category=Category.FOOD,
                amount_cents=500,
                note="n" * 141,
                expense_id="long",
            )
        assert await ledger.expenses() == []

    _run(scenario())
