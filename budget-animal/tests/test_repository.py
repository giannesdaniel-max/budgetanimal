import asyncio
import json
from datetime import date, datetime, time, timezone
from pathlib import Path

import pytest

from budget_animal.models import new_expense
from budget_animal.paths import default_store_path
from budget_animal.repository import JsonFileBudgetRepository, RepositoryError, read_budget_file


def _expense(expense_id: str, hour: int, night: date | None = None):
    evening = night or date(2026, 6, 15)
    return new_expense(
        amount_cents=1000,
        category_id="drinks",
        created_at=datetime(2026, 6, 15, hour, 0, tzinfo=timezone.utc),
        night_date=evening,
        expense_id=expense_id,
    )


def test_missing_file_is_the_default_budget_and_is_not_created(tmp_path: Path):
    path = tmp_path / "expenses.json"

    async def scenario() -> list[str]:
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        categories = [category.id for category in await repo.list_categories()]
        expenses = await repo.list_expenses()
        return categories, expenses

    categories, expenses = asyncio.run(scenario())
    assert categories == ["drinks", "entry", "taxi", "food", "other"]
    assert expenses == []
    assert not path.exists()


def test_roundtrip_is_newest_night_first_and_reloads(tmp_path: Path):
    path = tmp_path / "nested" / "expenses.json"
    early = _expense("early", 20, date(2026, 6, 14))
    late = _expense("late", 23, date(2026, 6, 15))

    async def scenario() -> tuple[list[str], list[str]]:
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        await repo.add_expense(late)
        await repo.add_expense(early)
        first_read = [item.id for item in await repo.list_expenses()]
        reopened = JsonFileBudgetRepository(path, tz=timezone.utc)
        second_read = [item.id for item in await reopened.list_expenses()]
        return first_read, second_read

    assert asyncio.run(scenario()) == (["late", "early"], ["late", "early"])
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["version"] == 4
    assert [item["id"] for item in payload["categories"]] == [
        "drinks",
        "entry",
        "taxi",
        "food",
        "other",
    ]
    assert "night_end" not in payload["settings"]
    assert payload["settings"]["counters_enabled"] is False
    assert payload["categories"][0]["kind"] == "night"
    assert payload["categories"][3]["kind"] == "daily"
    assert not (tmp_path / "nested" / "expenses.json.tmp").exists()


def test_version_1_file_migrates_a_two_am_round_onto_the_previous_night(tmp_path: Path):
    path = tmp_path / "expenses.json"
    path.write_text(
        json.dumps(
            {
                "version": 1,
                "expenses": [
                    {
                        "id": "late",
                        "amount_cents": 500,
                        "category": "drinks",
                        "note": "one more",
                        "created_at": "2026-12-17T02:15:00.000000Z",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    async def scenario():
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        expenses = await repo.list_expenses()
        return expenses

    expenses = asyncio.run(scenario())
    assert expenses[0].category_id == "drinks"
    assert expenses[0].night_date == date(2026, 12, 16)
    assert expenses[0].note == "one more"
    migrated = json.loads(path.read_text(encoding="utf-8"))
    assert migrated["version"] == 4
    assert migrated["expenses"][0]["category_id"] == "drinks"
    assert migrated["expenses"][0]["night_date"] == "2026-12-16"


def test_corrupt_file_recovers_without_crashing(tmp_path: Path):
    path = tmp_path / "expenses.json"
    path.write_text("{", encoding="utf-8")
    repo = JsonFileBudgetRepository(path, tz=timezone.utc)

    expenses = asyncio.run(repo.list_expenses())
    assert expenses == []
    assert repo.recovery_notice
    assert (tmp_path / "expenses.json.corrupt").read_text(encoding="utf-8") == "{"


def test_duplicate_id_is_rejected_and_the_file_stays(tmp_path: Path):
    path = tmp_path / "expenses.json"
    original = _expense("same", 21)

    async def scenario() -> None:
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        await repo.add_expense(original)
        with pytest.raises(RepositoryError, match="already saved"):
            await repo.add_expense(original)
        assert [item.id for item in await repo.list_expenses()] == ["same"]

    asyncio.run(scenario())
    assert len(read_budget_file(path, tz=timezone.utc)[0].expenses) == 1


def test_update_and_night_plan_roundtrip(tmp_path: Path):
    path = tmp_path / "expenses.json"
    from budget_animal.models import NightPlan, Settings

    async def scenario() -> tuple[int, int | None]:
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        await repo.add_expense(_expense("keep", 21))
        await repo.update_expense(_expense("keep", 21, date(2026, 6, 13)))
        await repo.save_settings(Settings(night_limit_cents=8000, month_limit_cents=None))
        await repo.upsert_night_plan(NightPlan(night=date(2026, 6, 15), limit_cents=5000))
        await repo.upsert_night_plan(NightPlan(night=date(2026, 6, 15), limit_cents=4000))
        expense = (await repo.list_expenses())[0]
        plans = await repo.list_night_plans()
        settings = await repo.get_settings()
        return expense.night_date, plans[0].limit_cents, settings.comment_language

    night, plan, language = asyncio.run(scenario())
    assert night == date(2026, 6, 13)
    assert plan == 4000
    assert language == "en"


def test_failed_write_leaves_the_previous_file(tmp_path: Path):
    blocker = tmp_path / "not-a-directory"
    blocker.write_text("leave me alone", encoding="utf-8")
    path = blocker / "expenses.json"
    repo = JsonFileBudgetRepository(path, tz=timezone.utc)

    with pytest.raises(RepositoryError, match="Couldn't save"):
        asyncio.run(repo.add_expense(_expense("nope", 22)))

    assert blocker.read_text(encoding="utf-8") == "leave me alone"
    assert not path.exists()


def test_store_path_override_and_xdg(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    custom = tmp_path / "custom.json"
    monkeypatch.setenv("BUDGET_ANIMAL_STORE", str(custom))
    assert default_store_path() == custom
    assert not custom.exists()

    monkeypatch.delenv("BUDGET_ANIMAL_STORE")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    assert default_store_path() == tmp_path / "xdg" / "budget-animal" / "expenses.json"
