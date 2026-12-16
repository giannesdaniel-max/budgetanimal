import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from budget_animal.models import Category, Expense, new_expense
from budget_animal.paths import default_store_path
from budget_animal.repository import (
    JsonFileExpenseRepository,
    RepositoryError,
    read_expense_file,
)


def _expense(expense_id: str, hour: int) -> Expense:
    return new_expense(
        amount_cents=1000,
        category=Category.DRINKS,
        created_at=datetime(2026, 6, 15, hour, 0, tzinfo=timezone.utc),
        expense_id=expense_id,
    )


def test_missing_file_is_an_empty_list_and_is_not_created(tmp_path: Path):
    path = tmp_path / "expenses.json"

    async def scenario() -> None:
        repo = JsonFileExpenseRepository(path)
        assert await repo.list_expenses() == []

    asyncio.run(scenario())
    assert not path.exists()


def test_roundtrip_is_newest_first_and_reloads_from_disk(tmp_path: Path):
    path = tmp_path / "nested" / "expenses.json"
    early = _expense("early", 20)
    late = _expense("late", 23)

    async def scenario() -> tuple[list[str], list[str]]:
        repo = JsonFileExpenseRepository(path)
        await repo.add_expense(late)
        await repo.add_expense(early)
        first_read = [item.id for item in await repo.list_expenses()]
        reopened = JsonFileExpenseRepository(path)
        second_read = [item.id for item in await reopened.list_expenses()]
        return first_read, second_read

    assert asyncio.run(scenario()) == (["late", "early"], ["late", "early"])
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["version"] == 1
    assert [item["id"] for item in payload["expenses"]] == ["early", "late"]
    assert not (tmp_path / "nested" / "expenses.json.tmp").exists()


def test_corrupt_file_is_not_overwritten(tmp_path: Path):
    path = tmp_path / "expenses.json"
    path.write_text("{", encoding="utf-8")
    repo = JsonFileExpenseRepository(path)

    with pytest.raises(RepositoryError, match="not valid JSON"):
        asyncio.run(repo.list_expenses())

    assert path.read_text(encoding="utf-8") == "{"


def test_duplicate_id_is_rejected_and_the_file_stays(tmp_path: Path):
    path = tmp_path / "expenses.json"
    original = _expense("same", 21)

    async def scenario() -> None:
        repo = JsonFileExpenseRepository(path)
        await repo.add_expense(original)
        with pytest.raises(RepositoryError, match="already saved"):
            await repo.add_expense(original)
        assert [item.id for item in await repo.list_expenses()] == ["same"]

    asyncio.run(scenario())
    assert len(read_expense_file(path)) == 1


def test_delete_missing_id_returns_false(tmp_path: Path):
    path = tmp_path / "expenses.json"

    async def scenario() -> bool:
        repo = JsonFileExpenseRepository(path)
        await repo.add_expense(_expense("keep", 21))
        return await repo.delete_expense("missing")

    assert asyncio.run(scenario()) is False


def test_failed_write_leaves_the_previous_file(tmp_path: Path):
    blocker = tmp_path / "not-a-directory"
    blocker.write_text("leave me alone", encoding="utf-8")
    path = blocker / "expenses.json"
    repo = JsonFileExpenseRepository(path)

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
