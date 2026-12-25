"""Reliability, restore, recurring expenses, CSV, and share-card dates."""

from __future__ import annotations

import asyncio
import json
from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from cryptography.fernet import Fernet

from budget_animal.card import render_story_card
from budget_animal.crypto import is_encrypted_blob
from budget_animal.display import story_date_label
from budget_animal.export import export_csv_bytes, export_csv_text, write_exports
from budget_animal.history import filter_history, history_total_cents, paginate_history
from budget_animal.ledger import Ledger
from budget_animal.models import ExpenseError, Settings, default_categories, new_expense
from budget_animal.months import previous_month, shift_month
from budget_animal.pin import MAX_LOCK_SECONDS, PinStore, lock_seconds_for, validate_pin
from budget_animal.prefs import save_ui_prefs
from budget_animal.privacy import restore_personal_data
from budget_animal.recap import build_recap
from budget_animal.repository import (
    JsonFileBudgetRepository,
    MissingEncryptionKeyError,
    backup_path,
)
from budget_animal.restore import RestoreError, parse_backup_file, parse_backup_text
from budget_animal.paths import ui_prefs_path


def _run(coro):
    return asyncio.run(coro)


def _expense(expense_id: str, *, cents: int = 1000, category: str = "drinks", night: date | None = None):
    evening = night or date(2026, 6, 15)
    return new_expense(
        amount_cents=cents,
        category_id=category,
        created_at=datetime(evening.year, evening.month, evening.day, 22, tzinfo=timezone.utc),
        night_date=evening,
        expense_id=expense_id,
    )


def test_missing_encryption_key_does_not_stash_or_overwrite(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    key = Fernet.generate_key()
    monkeypatch.setenv("BUDGET_ANIMAL_KEY", key.decode("ascii"))
    path = tmp_path / "expenses.json"

    async def seed() -> None:
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        await repo.save_settings(Settings(None, None, encryption_enabled=True))
        await repo.add_expense(_expense("keep"))

    _run(seed())
    original = path.read_bytes()
    assert is_encrypted_blob(original)
    monkeypatch.delenv("BUDGET_ANIMAL_KEY")
    key_file = path.with_name(path.name + ".key")
    if key_file.exists():
        key_file.unlink()

    repo = JsonFileBudgetRepository(path, tz=timezone.utc)
    with pytest.raises(MissingEncryptionKeyError):
        _run(repo.list_expenses())
    assert path.read_bytes() == original
    assert not path.with_name(path.name + ".corrupt").exists()
    assert is_encrypted_blob(path.read_bytes())


def test_enabling_encryption_rewrites_plaintext_backup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    key = Fernet.generate_key()
    monkeypatch.setenv("BUDGET_ANIMAL_KEY", key.decode("ascii"))
    path = tmp_path / "expenses.json"

    async def scenario() -> None:
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        await repo.add_expense(_expense("plain"))
        await repo.add_expense(_expense("second", cents=500))
        bak = backup_path(path)
        assert bak.exists()
        assert not is_encrypted_blob(bak.read_bytes())
        await repo.save_settings(Settings(None, None, encryption_enabled=True))

    _run(scenario())
    bak = backup_path(path)
    assert is_encrypted_blob(path.read_bytes())
    assert bak.exists()
    assert is_encrypted_blob(bak.read_bytes())
    assert b"plain" not in bak.read_bytes()


def test_wipe_also_deletes_ui_preferences(tmp_path: Path):
    path = tmp_path / "expenses.json"

    async def scenario() -> None:
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        await repo.add_expense(_expense("gone"))
        save_ui_prefs(path, language="el", theme="dark")
        assert ui_prefs_path(path).exists()
        await repo.wipe()

    _run(scenario())
    assert not path.exists()
    assert not ui_prefs_path(path).exists()


def test_pin_requires_ascii_digits_and_caps_lockout():
    assert validate_pin("2468") == "2468"
    with pytest.raises(Exception):
        validate_pin("１２３４")
    with pytest.raises(Exception):
        validate_pin("12ab")
    assert lock_seconds_for(5) == 30
    assert lock_seconds_for(20) == MAX_LOCK_SECONDS
    assert lock_seconds_for(80) == MAX_LOCK_SECONDS


def test_corrupt_pin_file_fails_closed(tmp_path: Path):
    store = PinStore(tmp_path / "expenses.json")
    store.path.write_text("{not-a-pin", encoding="utf-8")
    assert store.enabled() is True
    assert store.damaged() is True
    assert store.unlock("1234") is False
    with pytest.raises(Exception):
        store.set_pin("1234")


def test_csv_export_uses_bom_and_human_columns(tmp_path: Path):
    payload = {
        "categories": [{"id": "drinks", "name": "Ποτά", "kind": "night"}],
        "expenses": [
            {
                "id": "x",
                "night_date": "2026-06-15",
                "category_id": "drinks",
                "amount_cents": 1250,
                "note": "βόλτα",
                "created_at": "2026-06-15T22:00:00.000000Z",
                "updated_at": "2026-06-15T22:00:00.000000Z",
            }
        ],
    }
    text = export_csv_text(payload)
    assert "category_name" in text
    assert "kind" in text
    assert "amount_eur" in text
    assert "Ποτά" in text
    assert "12.50" in text
    raw = export_csv_bytes(payload)
    assert raw.startswith(b"\xef\xbb\xbf")
    json_path, csv_path = write_exports(tmp_path / "exports", payload)
    assert csv_path.read_bytes().startswith(b"\xef\xbb\xbf")
    assert json_path.exists()


def test_greek_story_card_uses_greek_month(tmp_path: Path):
    night = date(2026, 6, 15)
    assert story_date_label(night, "el") == "15 ΙΟΥΝ 2026"
    assert story_date_label(night, "en") == "15 JUN 2026"
    recap = build_recap(
        expenses=[_expense("a", night=night)],
        categories=default_categories(),
        night=night,
        limit_cents=4000,
        language="el",
    )
    path = render_story_card(recap, tmp_path / "card.png", language="el")
    assert path.exists()


def test_history_filter_total_and_pagination():
    categories = {item.id: item for item in default_categories()}
    expenses = [
        _expense("a", cents=500, night=date(2026, 6, 15)),
        _expense("b", cents=700, category="food", night=date(2026, 5, 2)),
        _expense("c", cents=300, night=date(2026, 6, 14)),
    ]
    june = filter_history(expenses, categories, year=2026, month=6)
    assert [item.id for item in june] == ["a", "c"]
    assert history_total_cents(june) == 800
    page, more = paginate_history(expenses, limit=2)
    assert [item.id for item in page] == ["a", "b"]
    assert more is True


def test_month_shift_and_home_comparison():
    assert shift_month(2026, 1, -1) == (2025, 12)
    assert previous_month(2026, 6) == (2026, 5)

    async def scenario() -> tuple[int, int]:
        ledger = Ledger(
            __import__("budget_animal.repository", fromlist=["InMemoryBudgetRepository"]).InMemoryBudgetRepository(),
            tz=timezone.utc,
        )
        moment = datetime(2026, 6, 15, 18, tzinfo=timezone.utc)
        await ledger.log(category_id="food", amount_cents=2000, night_date=date(2026, 5, 10), now=moment, expense_id="may")
        await ledger.log(category_id="food", amount_cents=3500, night_date=date(2026, 6, 10), now=moment, expense_id="june")
        return await ledger.month_comparison(now=moment, year=2026, month=6)

    assert _run(scenario()) == (3500, 2000)


def test_json_restore_rejects_invalid_and_keeps_data(tmp_path: Path):
    path = tmp_path / "expenses.json"
    backup = tmp_path / "broken.json"
    backup.write_text("{nope", encoding="utf-8")

    async def scenario() -> list[str]:
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        ledger = Ledger(repo, tz=timezone.utc)
        await ledger.log(
            category_id="drinks",
            amount_cents=900,
            night_date=date(2026, 6, 15),
            now=datetime(2026, 6, 15, 22, tzinfo=timezone.utc),
            expense_id="keep",
        )
        with pytest.raises(RestoreError):
            await restore_personal_data(ledger, backup)
        return [item.id for item in await ledger.expenses()]

    assert _run(scenario()) == ["keep"]
    with pytest.raises(RestoreError):
        parse_backup_file(backup)
    with pytest.raises(RestoreError):
        parse_backup_text("[]")


def test_json_restore_replaces_store_from_export(tmp_path: Path):
    path = tmp_path / "expenses.json"
    export_path = tmp_path / "budget-animal-export.json"

    async def scenario() -> tuple[list[str], list[str]]:
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        ledger = Ledger(repo, tz=timezone.utc)
        moment = datetime(2026, 6, 15, 22, tzinfo=timezone.utc)
        await ledger.log(category_id="taxi", amount_cents=800, night_date=date(2026, 6, 15), now=moment, expense_id="ride")
        payload = await ledger.export_payload()
        export_path.write_text(json.dumps(payload), encoding="utf-8")
        await ledger.log(category_id="food", amount_cents=400, night_date=date(2026, 6, 15), now=moment, expense_id="meal")
        before = [item.id for item in await ledger.expenses()]
        await restore_personal_data(ledger, export_path)
        after = [item.id for item in await ledger.expenses()]
        return before, after

    before, after = _run(scenario())
    assert "meal" in before and "ride" in before
    assert after == ["ride"]


def test_recurring_expense_logs_once_per_month():
    async def scenario() -> tuple[int, str | None]:
        ledger = Ledger(
            __import__("budget_animal.repository", fromlist=["InMemoryBudgetRepository"]).InMemoryBudgetRepository(),
            tz=timezone.utc,
        )
        created = await ledger.add_recurring(name="Rent", amount_cents=50_000, category_id="other")
        moment = datetime(2026, 6, 2, 10, tzinfo=timezone.utc)
        first = await ledger.log_recurring(created.id, now=moment)
        with pytest.raises(ExpenseError, match="already logged"):
            await ledger.log_recurring(created.id, now=moment)
        items = await ledger.list_recurring()
        expenses = await ledger.expenses()
        return len(expenses), items[0].last_logged_month, first.expense.amount_cents

    count, month, amount = _run(scenario())
    assert count == 1
    assert month == "2026-06"
    assert amount == 50_000
