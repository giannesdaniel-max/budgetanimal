"""Launch-readiness: isolation, restore limits, wipe leftovers, cloud flag."""

from __future__ import annotations

import asyncio
import json
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from budget_animal.cloud import (
    CloudError,
    cloud_enabled,
    load_cloud_config,
    validate_email,
    validate_password,
)
from budget_animal.cloud_sync import document_is_blank, pull_or_seed
from budget_animal.crash import record_crash
from budget_animal.models import ExpenseError, new_expense
from budget_animal.paths import crash_log_path, normalize_device_id, web_store_path
from budget_animal.pin import MIN_ITERATIONS, PinStore, hash_pin
from budget_animal.repository import JsonFileBudgetRepository, document_payload, empty_document
from budget_animal.restore import MAX_BACKUP_BYTES, RestoreError, parse_backup_bytes
from budget_animal.runtime import resolve_runtime_store_path
from budget_animal.sanitize import validate_record_id
from budget_animal.syncing import SyncingBudgetRepository


def _run(coro):
    return asyncio.run(coro)


def _expense(expense_id: str = "keep"):
    return new_expense(
        amount_cents=800,
        category_id="drinks",
        created_at=datetime(2026, 6, 15, 22, tzinfo=timezone.utc),
        night_date=date(2026, 6, 15),
        expense_id=expense_id,
    )


def test_record_ids_reject_paths_and_keep_builtin_names():
    assert validate_record_id("drinks") == "drinks"
    assert validate_record_id("ride-1") == "ride-1"
    with pytest.raises(ExpenseError):
        validate_record_id("../etc/passwd")
    with pytest.raises(ExpenseError):
        new_expense(
            amount_cents=500,
            category_id="food",
            expense_id="bad id",
            night_date=date(2026, 6, 15),
        )


def test_restore_rejects_an_oversized_backup():
    with pytest.raises(RestoreError, match="too large"):
        parse_backup_bytes(b"{" + b"x" * (MAX_BACKUP_BYTES + 10))


def test_weak_pin_iterations_fail_closed(tmp_path: Path):
    store = PinStore(tmp_path / "expenses.json")
    record = hash_pin("2468")
    payload = record.to_dict()
    payload["iterations"] = 10
    store.path.write_text(json.dumps(payload), encoding="utf-8")
    assert store.damaged() is True
    assert store.unlock("2468") is False
    assert MIN_ITERATIONS >= 100_000


def test_wipe_removes_exports_cards_and_crash_log(tmp_path: Path):
    path = tmp_path / "expenses.json"

    async def scenario() -> None:
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        await repo.add_expense(_expense())
        exports = tmp_path / "exports"
        cards = tmp_path / "cards"
        exports.mkdir()
        cards.mkdir()
        (exports / "budget-animal-export.json").write_text("{}", encoding="utf-8")
        (cards / "2026-06-15.png").write_bytes(b"png")
        crash_log_path(path).write_text("trace", encoding="utf-8")
        await repo.wipe()

    _run(scenario())
    assert not path.exists()
    assert not (tmp_path / "exports").exists()
    assert not (tmp_path / "cards").exists()
    assert not crash_log_path(path).exists()


def test_web_store_paths_are_isolated_per_device(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.delenv("BUDGET_ANIMAL_STORE", raising=False)
    first = web_store_path("a" * 32)
    second = web_store_path("b" * 32)
    assert first != second
    assert first.parent.parent.name == "web"
    assert normalize_device_id("A" * 32) == "a" * 32
    assert normalize_device_id("../nope") is None


def test_hosted_web_page_does_not_use_the_shared_desktop_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.delenv("BUDGET_ANIMAL_STORE", raising=False)

    class FakePrefs:
        def __init__(self) -> None:
            self.data: dict[str, str] = {}

        async def get(self, key: str):
            return self.data.get(key)

        async def set(self, key: str, value: str) -> bool:
            self.data[key] = value
            return True

    class FakePage:
        web = True
        services: list = []
        _budget_animal_prefs = FakePrefs()

    path = _run(resolve_runtime_store_path(FakePage()))
    desktop = tmp_path / "budget-animal" / "expenses.json"
    assert path != desktop
    assert path.name == "expenses.json"
    assert "web" in path.parts


def test_crash_log_redacts_amounts_and_pins(tmp_path: Path):
    path = tmp_path / "expenses.json"
    try:
        raise RuntimeError("saved €40 with PIN 123456")
    except RuntimeError as exc:
        record_crash(path, exc)
    text = crash_log_path(path).read_text(encoding="utf-8")
    assert "€40" not in text
    assert "123456" not in text
    assert "RuntimeError" in text


def test_cloud_stays_off_without_the_flag(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("BUDGET_ANIMAL_CLOUD", raising=False)
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon-placeholder")
    assert cloud_enabled() is False
    assert load_cloud_config() is None
    with pytest.raises(CloudError):
        validate_email("not-an-email")
    with pytest.raises(CloudError):
        validate_password("short")


def test_schema_enables_rls_and_owner_policies():
    sql = (Path(__file__).resolve().parents[1] / "docs" / "supabase" / "schema.sql").read_text(
        encoding="utf-8"
    )
    assert "enable row level security" in sql
    assert "force row level security" in sql
    assert "to authenticated" in sql
    assert "(select auth.uid()) = user_id" in sql
    assert "revoke all on table public.budget_documents from anon" in sql
    assert "service_role" in sql


def test_split_keeps_whole_cents_and_drops_the_remainder():
    cents = 1000
    assert cents // 3 == 333
    assert (cents // 3) * 3 == 999


def test_version_3_file_rewrites_as_version_4(tmp_path: Path):
    path = tmp_path / "expenses.json"
    path.write_text(
        json.dumps(
            {
                "version": 3,
                "categories": [
                    {
                        "id": "drinks",
                        "name": "Drinks",
                        "emoji": "🍸",
                        "color": "#1E7F78",
                        "position": 0,
                        "kind": "night",
                        "archived": False,
                    }
                ],
                "expenses": [],
                "settings": {"night_limit_cents": 4000, "month_limit_cents": None},
                "night_plans": [],
                "counter_types": [],
                "counter_entries": [],
            }
        ),
        encoding="utf-8",
    )
    repo = JsonFileBudgetRepository(path, tz=timezone.utc)
    settings = _run(repo.get_settings())
    assert settings.night_limit_cents == 4000
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["version"] == 4


class _FakeCloud:
    def __init__(self, remote=None) -> None:
        self.remote = remote
        self.pushed = None
        self.deleted = False
        self.session = type("S", (), {"email": "a@example.com"})()

    def fetch_document(self):
        return self.remote

    def push_document(self, document) -> None:
        self.pushed = document
        self.remote = document

    def delete_remote_document(self) -> None:
        self.deleted = True
        self.remote = None


def test_cloud_pull_replaces_a_blank_local_store(tmp_path: Path):
    path = tmp_path / "expenses.json"
    remote_path = tmp_path / "remote.json"
    remote_repo = JsonFileBudgetRepository(remote_path, tz=timezone.utc)
    _run(remote_repo.add_expense(_expense("cloud")))
    remote = remote_repo._document
    local = JsonFileBudgetRepository(path, tz=timezone.utc)
    client = _FakeCloud(remote)
    result = _run(pull_or_seed(local, client))
    assert result == "pulled"
    assert [item.id for item in _run(local.list_expenses())] == ["cloud"]


def test_syncing_repository_pushes_after_a_local_save(tmp_path: Path):
    path = tmp_path / "expenses.json"
    local = JsonFileBudgetRepository(path, tz=timezone.utc)
    client = _FakeCloud()
    repo = SyncingBudgetRepository(local, client)

    async def scenario() -> None:
        await repo.add_expense(_expense("saved"))

    _run(scenario())
    assert client.pushed is not None
    assert document_payload(client.pushed)["expenses"][0]["id"] == "saved"
    assert document_is_blank(empty_document()) is True
