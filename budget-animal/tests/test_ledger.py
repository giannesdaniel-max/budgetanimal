import asyncio
from datetime import date, datetime, time, timezone

import pytest

from budget_animal.ledger import Ledger
from budget_animal.limits import LimitCrossing, LimitLevel
from budget_animal.models import ExpenseError, Settings
from budget_animal.repository import InMemoryBudgetRepository


def _run(coro):
    return asyncio.run(coro)


def _ledger() -> Ledger:
    return Ledger(InMemoryBudgetRepository(), tz=timezone.utc)


def test_log_splits_nights_and_a_plan_overrides_the_default():
    async def scenario() -> None:
        ledger = _ledger()
        await ledger.save_settings(
            Settings(night_limit_cents=5000, month_limit_cents=10_000, night_end=time(6, 0))
        )
        moment = datetime(2026, 12, 17, 1, 0, tzinfo=timezone.utc)
        await ledger.set_night_plan(date(2026, 12, 16), "20")
        first = await ledger.log(
            category_id="drinks",
            amount_cents=1500,
            note="  round  ",
            created_at=moment,
            now=moment,
            expense_id="late",
        )
        assert first.expense.note == "round"
        assert first.expense.night_date == date(2026, 12, 16)
        assert first.warnings == ()

        second = await ledger.log(
            category_id="taxi",
            amount_cents=600,
            created_at=moment,
            night_date=date(2026, 12, 16),
            now=moment,
            expense_id="ride",
        )
        assert second.warnings[0].scope == "night"
        assert second.warnings[0].crossing == LimitCrossing.OVER
        assert second.warnings[0].spent_cents == 2100
        assert second.warnings[0].limit_cents == 2000

        home = await ledger.home(now=moment)
        assert home.tonight == date(2026, 12, 16)
        assert home.night.spent_cents == 2100
        assert home.night.level == LimitLevel.OVER
        assert home.using_plan is True
        assert home.month == 12

        with pytest.raises(ExpenseError, match="hasn't started"):
            await ledger.log(
                category_id="food",
                amount_cents=500,
                night_date=date(2026, 12, 18),
                now=moment,
            )

    _run(scenario())


def test_editing_moves_a_round_to_another_night():
    async def scenario() -> None:
        ledger = _ledger()
        moment = datetime(2026, 6, 15, 22, 0, tzinfo=timezone.utc)
        await ledger.log(
            category_id="food",
            amount_cents=1500,
            created_at=moment,
            now=moment,
            expense_id="meal",
        )
        moved = await ledger.update(
            "meal",
            category_id="food",
            amount_cents=1800,
            note="late table",
            night_date=date(2026, 6, 14),
            now=moment,
        )
        assert moved.expense.night_date == date(2026, 6, 14)
        assert moved.expense.amount_cents == 1800
        assert (await ledger.night_progress(date(2026, 6, 15))).spent_cents == 0
        assert (await ledger.night_progress(date(2026, 6, 14))).spent_cents == 1800

    _run(scenario())


def test_deleting_a_used_category_archives_it():
    async def scenario() -> None:
        ledger = _ledger()
        moment = datetime(2026, 6, 15, 22, 0, tzinfo=timezone.utc)
        await ledger.log(
            category_id="drinks",
            amount_cents=500,
            created_at=moment,
            now=moment,
            expense_id="beer",
        )
        assert await ledger.remove_category("drinks") == "archived"
        active = [category.id for category in await ledger.active_categories()]
        assert "drinks" not in active
        with pytest.raises(ExpenseError, match="archived"):
            await ledger.log(
                category_id="drinks",
                amount_cents=500,
                created_at=moment,
                now=moment,
            )
        edited = await ledger.update(
            "beer",
            category_id="drinks",
            amount_cents=700,
            note="",
            night_date=date(2026, 6, 15),
            now=moment,
        )
        assert edited.expense.category_id == "drinks"
        assert await ledger.remove_category("entry") == "deleted"
        await ledger.restore_category("drinks")
        assert "drinks" in [category.id for category in await ledger.active_categories()]

    _run(scenario())


def test_reorder_and_rename_and_duplicate_names():
    async def scenario() -> None:
        ledger = _ledger()
        await ledger.move_category("food", -1)
        ids = [category.id for category in await ledger.active_categories()]
        assert ids.index("food") == ids.index("taxi") - 1 or ids[ids.index("taxi") + 1] == "food"
        # food was position 3, taxi is 2, moving food up swaps them.
        assert ids[2] == "food"
        assert ids[3] == "taxi"
        await ledger.update_category("food", name="Kitchen", emoji="🍕", color="#D6FF4A")
        renamed = next(category for category in await ledger.categories() if category.id == "food")
        assert renamed.name == "Kitchen"
        assert renamed.emoji == "🍕"
        with pytest.raises(ExpenseError, match="already have"):
            await ledger.add_category(name="kitchen", emoji="🍜", color="#FF2E97")
        created = await ledger.add_category(name="Shots", emoji="🥃", color="#FF2E97")
        assert created.id != "shots" or created.name == "Shots"
        assert created.name == "Shots"

    _run(scenario())


def test_near_limit_warning_and_invalid_draft_is_not_stored():
    async def scenario() -> None:
        ledger = _ledger()
        await ledger.save_settings(
            Settings(night_limit_cents=1000, month_limit_cents=None, night_end=time(6, 0))
        )
        moment = datetime(2026, 6, 15, 21, 0, tzinfo=timezone.utc)
        result = await ledger.log(
            category_id="drinks",
            amount_cents=800,
            created_at=moment,
            now=moment,
            expense_id="close",
        )
        assert result.warnings[0].crossing == LimitCrossing.NEAR
        with pytest.raises(ExpenseError):
            await ledger.log(category_id="food", amount_cents=0, now=moment)
        assert len(await ledger.expenses()) == 1

    _run(scenario())


def test_delete_and_restore():
    async def scenario() -> None:
        ledger = _ledger()
        moment = datetime(2026, 6, 15, 21, 0, tzinfo=timezone.utc)
        await ledger.log(
            category_id="drinks",
            amount_cents=500,
            created_at=moment,
            now=moment,
            expense_id="beer",
        )
        removed = await ledger.delete("beer")
        assert removed is not None
        assert await ledger.expenses() == []
        restored = await ledger.restore(removed)
        assert restored.expense.id == "beer"
        assert await ledger.delete("missing") is None

    _run(scenario())
