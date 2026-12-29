"""Repeat-last-drink selection, current time, limits, undo, and empty state."""

from __future__ import annotations

import asyncio
from datetime import date, datetime, timezone
from pathlib import Path

from budget_animal.ledger import Ledger
from budget_animal.limits import LimitCrossing
from budget_animal.models import Settings, SpendingCategory, default_categories, new_expense
from budget_animal.repeat_drink import find_last_drink, is_drink_category, repeat_last_drink
from budget_animal.repository import InMemoryBudgetRepository, JsonFileBudgetRepository
from budget_animal.theme import CANONICAL_SWATCHES


def _run(coro):
    return asyncio.run(coro)


def _ledger() -> Ledger:
    return Ledger(InMemoryBudgetRepository(), tz=timezone.utc)


def _expense(
    expense_id: str,
    *,
    category: str = "drinks",
    cents: int = 800,
    hour: int = 22,
    night: date | None = None,
    note: str = "",
):
    evening = night or date(2026, 6, 15)
    return new_expense(
        amount_cents=cents,
        category_id=category,
        note=note,
        created_at=datetime(evening.year, evening.month, evening.day, hour, 0, tzinfo=timezone.utc),
        night_date=evening,
        expense_id=expense_id,
    )


def test_drink_categories_include_renamed_and_greek_names():
    drinks = SpendingCategory("drinks", "Drinks", "🍸", CANONICAL_SWATCHES[0], 0)
    beer = SpendingCategory("house", "Beer", "🍺", CANONICAL_SWATCHES[0], 1)
    greek = SpendingCategory("pot", "Μπύρα", "🍺", CANONICAL_SWATCHES[0], 2)
    taxi = SpendingCategory("taxi", "Taxi", "🚕", CANONICAL_SWATCHES[2], 3)
    food = SpendingCategory("food", "Food", "🍔", CANONICAL_SWATCHES[3], 4)
    assert is_drink_category(drinks) is True
    assert is_drink_category(beer) is True
    assert is_drink_category(greek) is True
    assert is_drink_category(taxi) is False
    assert is_drink_category(food) is False


def test_last_drink_skips_later_taxi_and_archived_categories():
    categories = default_categories()
    archived = SpendingCategory(
        "old-beer",
        "Beer",
        "🍺",
        CANONICAL_SWATCHES[0],
        9,
        archived=True,
    )
    expenses = [
        _expense("taxi", category="taxi", hour=23),
        _expense("first", cents=500, hour=21, note="ipa"),
        _expense("gone", category="old-beer", hour=23),
    ]
    match = find_last_drink(expenses, [*categories, archived])
    assert match is not None
    assert match.id == "first"
    assert find_last_drink([_expense("ride", category="taxi")], categories) is None
    assert find_last_drink([], categories) is None


def test_repeat_uses_current_time_and_keeps_amount_and_note():
    async def scenario() -> None:
        ledger = _ledger()
        first = datetime(2026, 6, 15, 22, 0, tzinfo=timezone.utc)
        later = datetime(2026, 6, 15, 23, 10, tzinfo=timezone.utc)
        await ledger.log(
            category_id="drinks",
            amount_cents=800,
            note="ipa",
            created_at=first,
            now=first,
            expense_id="first",
        )
        result = await repeat_last_drink(ledger, now=later)
        assert result is not None
        assert result.expense.id != "first"
        assert result.expense.amount_cents == 800
        assert result.expense.note == "ipa"
        assert result.expense.category_id == "drinks"
        assert result.expense.created_at == later
        assert result.expense.night_date == date(2026, 6, 15)
        saved = await ledger.expenses()
        assert len(saved) == 2

    _run(scenario())


def test_repeat_empty_when_nothing_to_copy():
    async def scenario() -> None:
        ledger = _ledger()
        moment = datetime(2026, 6, 15, 22, 0, tzinfo=timezone.utc)
        assert await repeat_last_drink(ledger, now=moment) is None
        await ledger.log(
            category_id="food",
            amount_cents=900,
            created_at=moment,
            now=moment,
            expense_id="meal",
        )
        assert await repeat_last_drink(ledger, now=moment) is None
        assert len(await ledger.expenses()) == 1

    _run(scenario())


def test_repeat_still_warns_when_the_night_limit_is_crossed():
    async def scenario() -> None:
        ledger = _ledger()
        await ledger.save_settings(Settings(night_limit_cents=1000, month_limit_cents=10_000))
        moment = datetime(2026, 6, 15, 22, 0, tzinfo=timezone.utc)
        await ledger.log(
            category_id="drinks",
            amount_cents=800,
            created_at=moment,
            now=moment,
            night_date=date(2026, 6, 15),
            expense_id="first",
        )
        result = await repeat_last_drink(
            ledger,
            now=datetime(2026, 6, 15, 22, 30, tzinfo=timezone.utc),
            night_date=date(2026, 6, 15),
        )
        assert result is not None
        assert result.warnings
        assert result.warnings[0].scope == "night"
        assert result.warnings[0].crossing == LimitCrossing.OVER
        assert result.warnings[0].spent_cents == 1600
        assert result.warnings[0].limit_cents == 1000

    _run(scenario())


def test_undo_repeat_removes_only_the_new_drink():
    async def scenario() -> None:
        ledger = _ledger()
        moment = datetime(2026, 6, 15, 22, 0, tzinfo=timezone.utc)
        await ledger.log(
            category_id="drinks",
            amount_cents=500,
            created_at=moment,
            now=moment,
            expense_id="first",
        )
        result = await repeat_last_drink(
            ledger,
            now=datetime(2026, 6, 15, 22, 5, tzinfo=timezone.utc),
        )
        assert result is not None
        removed = await ledger.delete(result.expense.id)
        assert removed is not None
        remaining = await ledger.expenses()
        assert [item.id for item in remaining] == ["first"]

    _run(scenario())


def test_existing_file_still_loads_after_a_repeat(tmp_path: Path):
    path = tmp_path / "expenses.json"

    async def scenario() -> None:
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        ledger = Ledger(repo, tz=timezone.utc)
        moment = datetime(2026, 6, 15, 22, 0, tzinfo=timezone.utc)
        await ledger.log(
            category_id="drinks",
            amount_cents=800,
            created_at=moment,
            now=moment,
            expense_id="first",
        )
        await repeat_last_drink(ledger, now=datetime(2026, 6, 15, 22, 20, tzinfo=timezone.utc))
        reopened = JsonFileBudgetRepository(path, tz=timezone.utc)
        loaded = await reopened.list_expenses()
        assert len(loaded) == 2
        assert {item.amount_cents for item in loaded} == {800}
        assert {item.category_id for item in loaded} == {"drinks"}

    _run(scenario())
