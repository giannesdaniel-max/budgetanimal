"""Bank-statement CSV detection, preview, duplicates, rules, and night marks."""

from __future__ import annotations

import asyncio
from datetime import date, datetime, timezone
from pathlib import Path

from budget_animal.csv_import import (
    ColumnMapping,
    build_preview,
    commit_preview,
    detect_decimal_comma,
    detect_delimiter,
    parse_statement_amount,
    parse_statement_date,
    read_csv_bytes,
)
from budget_animal.csv_rules import CategoryRule, default_rules, load_rules, match_rule, save_rules
from budget_animal.export import export_csv_bytes, write_expenses_csv
from budget_animal.ledger import Ledger
from budget_animal.models import default_categories, new_expense
from budget_animal.repository import InMemoryBudgetRepository


TODAY = date(2026, 12, 20)


def _run(coro):
    return asyncio.run(coro)


def test_detects_semicolon_and_decimal_comma():
    text = "Ημερομηνία;Περιγραφή;Ποσό\n13/12/2026;Lidl Αθήνα;12,50\n"
    assert detect_delimiter(text) == ";"
    detected = read_csv_bytes(text.encode("utf-8"))
    assert detected.delimiter == ";"
    assert detected.mapping.date == 0
    assert detected.mapping.description == 1
    assert detected.mapping.amount == 2
    assert detected.decimal_comma is True
    assert detected.date_order == "dmy"


def test_detects_tab_and_us_dates():
    raw = "Date\tMemo\tAmount\n12/13/2026\tCoffee shop\t4.50\n12/14/2026\tTaxi\t9.00\n"
    detected = read_csv_bytes(raw.encode("utf-8"))
    assert detected.delimiter == "\t"
    assert detected.date_order == "mdy"
    assert detected.decimal_comma is False


def test_parses_common_bank_amounts_and_dates():
    assert parse_statement_date("2026-12-13") == date(2026, 12, 13)
    assert parse_statement_date("13/12/2026", "dmy") == date(2026, 12, 13)
    assert parse_statement_date("13.12.2026", "dmy") == date(2026, 12, 13)
    assert parse_statement_date("12/13/2026", "mdy") == date(2026, 12, 13)
    assert parse_statement_date("13 Dec 2026") == date(2026, 12, 13)
    cents, kind = parse_statement_amount("1.234,56", decimal_comma=True)
    assert (cents, kind) == (123456, "debit")
    cents, kind = parse_statement_amount("-12,50 €", decimal_comma=True)
    assert (cents, kind) == (1250, "debit")
    cents, kind = parse_statement_amount("+40.00", decimal_comma=False)
    assert (cents, kind) == (4000, "credit")
    cents, kind = parse_statement_amount("(8.00)", decimal_comma=False)
    assert (cents, kind) == (800, "debit")
    assert detect_decimal_comma(["12,50", "3,10"]) is True
    assert detect_decimal_comma(["12.50", "3.10"]) is False


def test_preview_skips_income_duplicates_and_keeps_daily_off_the_night():
    csv_text = (
        "Date,Description,Amount\n"
        "13/12/2026,Lidl Athens,-12.50\n"
        "13/12/2026,Salary,+900.00\n"
        "14/12/2026,Corner bar,18.00\n"
        "13/12/2026,Lidl Athens,12.50\n"
    )
    detected = read_csv_bytes(csv_text.encode("utf-8"))
    existing = [
        new_expense(
            amount_cents=1250,
            category_id="food",
            note="Lidl Athens",
            night_date=date(2026, 12, 13),
            created_at=datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc),
            expense_id="already",
        )
    ]
    rows = build_preview(
        detected,
        categories=default_categories(),
        rules=default_rules(),
        expenses=existing,
        today=TODAY,
    )
    lidl = rows[0]
    salary = rows[1]
    bar = rows[2]
    again = rows[3]
    assert lidl.duplicate is True
    assert lidl.importable is False
    assert salary.skip_reason == "income"
    assert bar.suggested_night is True
    assert bar.mark_as_night is False
    assert bar.category_id == "other"
    assert bar.importable is True
    assert again.duplicate is True


def test_marked_night_row_uses_a_night_category():
    csv_text = "Date,Description,Amount\n14/12/2026,Corner bar,18.00\n"
    detected = read_csv_bytes(csv_text.encode("utf-8"))
    rows = build_preview(
        detected,
        categories=default_categories(),
        rules=default_rules(),
        expenses=[],
        today=TODAY,
        night_marks={0: True},
    )
    assert rows[0].mark_as_night is True
    assert rows[0].category_id == "drinks"


def test_commit_import_does_not_count_unmarked_daily_rows_as_night():
    async def scenario() -> None:
        ledger = Ledger(InMemoryBudgetRepository(), tz=timezone.utc)
        csv_text = (
            "Date;Description;Amount\n"
            "13/12/2026;Lidl Αθήνα;12,50\n"
            "14/12/2026;Corner bar;18,00\n"
        )
        detected = read_csv_bytes(csv_text.encode("utf-8"))
        rows = build_preview(
            detected,
            categories=await ledger.categories(),
            rules=default_rules(),
            expenses=[],
            today=TODAY,
        )
        result = await commit_preview(
            ledger,
            rows,
            categories=await ledger.categories(),
            today=TODAY,
            now=datetime(2026, 12, 20, 15, 0, tzinfo=timezone.utc),
        )
        assert result.imported == 2
        night = await ledger.night_progress(date(2026, 12, 14))
        assert night.spent_cents == 0
        month = await ledger.home(now=datetime(2026, 12, 20, 15, 0, tzinfo=timezone.utc))
        assert month.month_progress.spent_cents == 3050
        expenses = await ledger.expenses()
        assert {expense.category_id for expense in expenses} <= {"food", "other"}

    _run(scenario())


def test_roundtrip_budget_animal_csv(tmp_path: Path):
    payload = {
        "categories": [{"id": "food", "name": "Food", "kind": "daily"}],
        "expenses": [
            {
                "id": "x",
                "night_date": "2026-12-13",
                "category_id": "food",
                "amount_cents": 1250,
                "note": "Lidl",
                "created_at": "2026-12-13T12:00:00.000000Z",
                "updated_at": "2026-12-13T12:00:00.000000Z",
            }
        ],
    }
    path = write_expenses_csv(tmp_path / "exports", payload)
    detected = read_csv_bytes(path.read_bytes())
    assert detected.mapping.date is not None
    assert detected.mapping.amount is not None
    rows = build_preview(
        detected,
        categories=default_categories(),
        rules=[],
        expenses=[],
        today=TODAY,
    )
    assert rows[0].amount_cents == 1250
    assert rows[0].night_date == date(2026, 12, 13)
    assert rows[0].category_id == "food"
    assert export_csv_bytes(payload).startswith(b"\xef\xbb\xbf")


def test_manual_mapping_and_debit_credit_columns():
    raw = "When,What,Out,In\n13/12/2026,Market,9.40,\n13/12/2026,Refund,,9.40\n"
    detected = read_csv_bytes(raw.encode("utf-8"))
    mapping = ColumnMapping(date=0, description=1, debit=2, credit=3)
    rows = build_preview(
        detected,
        mapping=mapping,
        categories=default_categories(),
        rules=default_rules(),
        expenses=[],
        today=TODAY,
    )
    assert rows[0].amount_cents == 940
    assert rows[0].importable is True
    assert rows[1].skip_reason == "income"


def test_rules_roundtrip(tmp_path: Path):
    store = tmp_path / "expenses.json"
    save_rules(store, [CategoryRule("lidl", "food")])
    loaded = load_rules(store)
    assert match_rule("LIDL Athens", loaded).category_id == "food"
    assert match_rule("Corner bar", default_rules()).category_id == "drinks"
    assert load_rules(tmp_path / "missing.json")[0].keyword == "supermarket"
