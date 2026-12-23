"""Step 4: storage hardening, PIN, encryption, GDPR, pacing, share-card safety."""

from __future__ import annotations

import asyncio
import json
import logging
import os
from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from PIL import Image

from budget_animal.card import HEIGHT, WIDTH, assert_share_safe, render_story_card
from budget_animal.crypto import decrypt_bytes, encrypt_bytes, is_encrypted_blob
from budget_animal.export import export_csv_text, export_json_bytes
from budget_animal.ledger import Ledger
from budget_animal.limits import LimitLevel
from budget_animal.models import ExpenseError, Settings, new_expense, parse_amount_to_cents
from budget_animal.pacing import month_pace
from budget_animal.pin import ITERATIONS, PinStore, hash_pin, lock_seconds_for, verify_pin
from budget_animal.privacy import confirmation_matches, erase_all_data, export_personal_data
from budget_animal.recap import build_recap
from budget_animal.repository import JsonFileBudgetRepository, backup_path, write_budget_file
from budget_animal.safe_log import safe_info
from budget_animal.sanitize import csv_safe_cell
from budget_animal.storage import FILE_MODE, atomic_write_bytes, file_mode


def _run(coro):
    return asyncio.run(coro)


def test_atomic_write_sets_restrictive_permissions(tmp_path: Path):
    path = tmp_path / "nested" / "store.json"
    atomic_write_bytes(path, b'{"ok": true}\n')
    assert path.read_bytes() == b'{"ok": true}\n'
    mode = file_mode(path)
    if os.name == "posix" and mode is not None:
        assert mode == FILE_MODE
        dir_mode = file_mode(path.parent)
        assert dir_mode == 0o700


def test_bak_backup_and_corrupt_primary_recovery(tmp_path: Path):
    path = tmp_path / "expenses.json"

    async def seed() -> None:
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        await repo.add_expense(
            new_expense(
                amount_cents=800,
                category_id="drinks",
                created_at=datetime(2026, 6, 15, 22, tzinfo=timezone.utc),
                night_date=date(2026, 6, 15),
                expense_id="keep",
            )
        )
        await repo.add_expense(
            new_expense(
                amount_cents=500,
                category_id="taxi",
                created_at=datetime(2026, 6, 15, 23, tzinfo=timezone.utc),
                night_date=date(2026, 6, 15),
                expense_id="ride",
            )
        )

    _run(seed())
    assert backup_path(path).exists()
    path.write_text("{not-json", encoding="utf-8")
    repo = JsonFileBudgetRepository(path, tz=timezone.utc)
    ids = [item.id for item in _run(repo.list_expenses())]
    assert "keep" in ids
    assert repo.recovery_notice
    restored = json.loads(path.read_text(encoding="utf-8"))
    assert restored["version"] == 4


def test_encryption_round_trip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    key = Fernet.generate_key()
    monkeypatch.setenv("BUDGET_ANIMAL_KEY", key.decode("ascii"))
    path = tmp_path / "expenses.json"
    blob = encrypt_bytes(b'{"hello": "world"}', key)
    assert is_encrypted_blob(blob)
    assert decrypt_bytes(blob, key) == b'{"hello": "world"}'

    async def scenario() -> None:
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        await repo.save_settings(Settings(None, None, encryption_enabled=True))
        await repo.add_expense(
            new_expense(
                amount_cents=1200,
                category_id="food",
                created_at=datetime(2026, 6, 15, 18, tzinfo=timezone.utc),
                night_date=date(2026, 6, 15),
                expense_id="meal",
            )
        )

    _run(scenario())
    raw = path.read_bytes()
    assert is_encrypted_blob(raw)
    reopened = JsonFileBudgetRepository(path, tz=timezone.utc)
    expenses = _run(reopened.list_expenses())
    assert expenses[0].id == "meal"
    assert expenses[0].updated_at is not None


def test_pin_hash_verify_and_lockout(tmp_path: Path):
    record = hash_pin("2468")
    assert record.iterations == ITERATIONS
    assert verify_pin("2468", record) is True
    assert verify_pin("0000", record) is False
    store = PinStore(tmp_path / "expenses.json")
    store.set_pin("135790")
    now = datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc)
    for _ in range(4):
        assert store.unlock("0000", now=now) is False
        assert store.locked_remaining(now=now) == 0
    assert store.unlock("0000", now=now) is False
    assert store.locked_remaining(now=now) == 30
    assert lock_seconds_for(5) == 30
    assert lock_seconds_for(6) == 60
    assert lock_seconds_for(7) == 120
    later = datetime(2026, 12, 21, 12, 0, 31, tzinfo=timezone.utc)
    assert store.unlock("135790", now=later) is True
    store.disable("135790")
    assert store.enabled() is False


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("=1+1", "'=1+1"),
        ("+cmd", "'+cmd"),
        ("-2", "'-2"),
        ("@sum", "'@sum"),
        ("\tsecret", "'\tsecret"),
        ("\rsecret", "'\rsecret"),
        ("plain", "plain"),
    ],
)
def test_csv_formula_injection_escaping(raw: str, expected: str):
    assert csv_safe_cell(raw) == expected


def test_csv_export_escapes_notes():
    payload = {
        "expenses": [
            {
                "id": "x",
                "night_date": "2026-06-15",
                "category_id": "drinks",
                "amount_cents": 500,
                "note": "=HYPERLINK(\"http://evil\")",
                "created_at": "2026-06-15T22:00:00.000000Z",
                "updated_at": "2026-06-15T22:00:00.000000Z",
            }
        ]
    }
    text = export_csv_text(payload)
    assert "'=HYPERLINK" in text
    blob = export_json_bytes(payload)
    assert b"amount_cents" in blob


def test_consent_timestamp_withdrawal_export_and_wipe(tmp_path: Path):
    path = tmp_path / "expenses.json"

    async def scenario() -> None:
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        ledger = Ledger(repo, tz=timezone.utc)
        settings = await ledger.consent_counters()
        assert settings.counters_consented is True
        assert settings.consent_timestamp
        beer = await ledger.add_counter_type(name="Beer", emoji="🍺")
        await ledger.bump_counter(beer.id, date(2026, 6, 15))
        json_path, csv_path = await export_personal_data(ledger, tmp_path / "exports")
        assert json_path.exists() and csv_path.exists()
        withdrawn = await ledger.withdraw_counter_consent()
        assert withdrawn.counters_consented is False
        assert withdrawn.consent_timestamp is None
        assert await ledger.list_counter_types() == []
        PinStore(path).set_pin("1234")
        with pytest.raises(ExpenseError):
            await erase_all_data(ledger, "nope")
        assert confirmation_matches("ΔΙΑΓΡΑΦΗ")
        await erase_all_data(ledger, "DELETE")
        assert await ledger.expenses() == []
        assert not path.exists()
        assert not backup_path(path).exists()
        assert PinStore(path).enabled() is False

    _run(scenario())


@pytest.mark.parametrize("raw", ["nan", "NaN", "inf", "-inf", "Infinity"])
def test_amount_parser_rejects_non_finite(raw: str):
    with pytest.raises(ExpenseError):
        parse_amount_to_cents(raw)


def test_notes_drop_control_characters():
    expense = new_expense(
        amount_cents=500,
        category_id="food",
        note="ok\x00\x07note",
        night_date=date(2026, 6, 15),
        expense_id="n1",
    )
    assert "\x00" not in expense.note
    assert expense.note == "oknote"


def test_share_card_and_logs_never_leak_money(tmp_path: Path, caplog: pytest.LogCaptureFixture):
    night = date(2026, 6, 15)
    recap = build_recap(
        expenses=[
            new_expense(
                amount_cents=1500,
                category_id="drinks",
                created_at=datetime(2026, 6, 15, 22, tzinfo=timezone.utc),
                night_date=night,
                expense_id="a",
            )
        ],
        categories=__import__("budget_animal.models", fromlist=["default_categories"]).default_categories(),
        night=night,
        limit_cents=4000,
        language="el",
    )
    path = render_story_card(recap, tmp_path / "card.png")
    image = Image.open(path)
    assert image.size == (WIDTH, HEIGHT)
    with pytest.raises(ValueError, match="money"):
        assert_share_safe(["Spent €40 tonight"])
    with pytest.raises(ValueError, match="money"):
        assert_share_safe(["EUR 12"])
    with pytest.raises(ValueError, match="money"):
        render_story_card(
            recap.__class__(
                night=recap.night,
                total_cents=recap.total_cents,
                limit_cents=recap.limit_cents,
                slices=recap.slices,
                title_en=recap.title_en,
                title_el=recap.title_el,
                comment="That was 40.00 on the tab",
            ),
            tmp_path / "bad.png",
        )
    with caplog.at_level(logging.INFO, logger="budget_animal"):
        safe_info("saved €40 with PIN 123456 and note taxi")
    joined = " ".join(record.getMessage() for record in caplog.records)
    assert "€40" not in joined
    assert "123456" not in joined


def test_monthly_pacing_and_category_limit():
    pace = month_pace(today=date(2026, 12, 10), spent_cents=20_000, limit_cents=31_000)
    assert pace.days_in_month == 31
    assert pace.expected_cents == (31_000 * 10) // 31
    assert pace.remaining_days == 22
    assert pace.pace_level == LimitLevel.NEAR
    ok = month_pace(today=date(2026, 12, 10), spent_cents=5_000, limit_cents=31_000)
    assert ok.pace_level == LimitLevel.OK
    over = month_pace(today=date(2026, 12, 10), spent_cents=40_000, limit_cents=31_000)
    assert over.pace_level == LimitLevel.OVER
    assert over.daily_allowance_cents == 0

    async def scenario() -> None:
        ledger = Ledger(
            __import__("budget_animal.repository", fromlist=["InMemoryBudgetRepository"]).InMemoryBudgetRepository(),
            tz=timezone.utc,
        )
        await ledger.update_category(
            "food",
            name="Food",
            emoji="🍔",
            color="#D6FF4A",
            month_limit_cents=3000,
        )
        food = next(item for item in await ledger.categories() if item.id == "food")
        assert food.month_limit_cents == 3000
        moment = datetime(2026, 12, 10, 18, tzinfo=timezone.utc)
        await ledger.log(
            category_id="food",
            amount_cents=2500,
            created_at=moment,
            now=moment,
            night_date=date(2026, 12, 10),
            expense_id="shop",
        )
        rows = await ledger.category_breakdown(now=moment)
        food_row = next(item for item in rows if item[0].id == "food")
        assert food_row[1] == 2500
        assert food_row[2] == 100

    _run(scenario())


def test_headless_store_override_needs_no_keyring(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    custom = tmp_path / "custom.json"
    monkeypatch.setenv("BUDGET_ANIMAL_STORE", str(custom))
    monkeypatch.delenv("BUDGET_ANIMAL_KEY", raising=False)

    async def scenario() -> int:
        repo = JsonFileBudgetRepository(custom, tz=timezone.utc)
        await repo.add_expense(
            new_expense(
                amount_cents=500,
                category_id="other",
                night_date=date(2026, 6, 15),
                created_at=datetime(2026, 6, 15, 12, tzinfo=timezone.utc),
                expense_id="z",
            )
        )
        return len(await repo.list_expenses())

    assert _run(scenario()) == 1
    write_budget_file(custom, _run(_document(custom)))


async def _document(path: Path):
    repo = JsonFileBudgetRepository(path, tz=timezone.utc)
    await repo.list_expenses()
    return repo._document
