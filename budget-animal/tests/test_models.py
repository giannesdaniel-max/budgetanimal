from datetime import datetime, timezone

import pytest

from budget_animal.models import (
    CATEGORIES,
    CATEGORY_LABELS,
    QUICK_AMOUNT_EUROS,
    Category,
    ExpenseError,
    expense_from_mapping,
    format_eur,
    new_expense,
    parse_amount_to_cents,
)


def test_categories_match_the_quick_entry_set():
    assert [category.value for category in CATEGORIES] == [
        "drinks",
        "entry",
        "taxi",
        "food",
        "other",
    ]
    assert set(CATEGORY_LABELS) == set(CATEGORIES)


def test_quick_amounts_are_whole_euros():
    assert QUICK_AMOUNT_EUROS == (5, 10, 15, 20, 30, 50)


@pytest.mark.parametrize(
    ("raw", "cents"),
    [
        ("10", 1000),
        ("10.5", 1050),
        ("10.50", 1050),
        ("10,50", 1050),
        ("€10", 1000),
        ("  € 12.5 ", 1250),
        ("0.05", 5),
        (".5", 50),
        ("10.", 1000),
        ("+8", 800),
        ("9999.99", 999_999),
    ],
)
def test_parse_amount_accepts_bar_prices(raw: str, cents: int):
    assert parse_amount_to_cents(raw) == cents


@pytest.mark.parametrize(
    "raw",
    ["", "   ", "€", "0", "0.00", "-5", "10.555", "1.2.3", "12,50.1", "abc", "10 euros", "10000"],
)
def test_parse_amount_rejects_junk(raw: str):
    with pytest.raises(ExpenseError):
        parse_amount_to_cents(raw)


def test_format_eur_drops_zero_cents():
    assert format_eur(0) == "€0"
    assert format_eur(1000) == "€10"
    assert format_eur(1050) == "€10.50"
    assert format_eur(5) == "€0.05"
    assert format_eur(-1050) == "-€10.50"


def test_new_expense_strips_the_note_and_stores_utc():
    expense = new_expense(
        amount_cents=1500,
        category=Category.TAXI,
        note="  home  ",
        created_at=datetime(2026, 6, 15, 22, 5, tzinfo=timezone.utc),
        expense_id="ride-1",
    )
    assert expense.id == "ride-1"
    assert expense.note == "home"
    assert expense.created_at == datetime(2026, 6, 15, 22, 5, tzinfo=timezone.utc)


def test_new_expense_treats_naive_timestamps_as_utc():
    expense = new_expense(
        amount_cents=500,
        category=Category.DRINKS,
        created_at=datetime(2026, 6, 15, 23, 0),
        expense_id="beer",
    )
    assert expense.created_at.tzinfo == timezone.utc
    assert expense.created_at.hour == 23


def test_new_expense_rejects_an_empty_or_huge_amount_and_a_long_note():
    with pytest.raises(ExpenseError):
        new_expense(amount_cents=0, category=Category.FOOD, expense_id="x")
    with pytest.raises(ExpenseError):
        new_expense(amount_cents=1_000_000, category=Category.FOOD, expense_id="x")
    with pytest.raises(ExpenseError):
        new_expense(
            amount_cents=100,
            category=Category.FOOD,
            note="x" * 141,
            expense_id="x",
        )
    with pytest.raises(ExpenseError):
        new_expense(amount_cents=True, category=Category.FOOD, expense_id="x")  # type: ignore[arg-type]


def test_expense_mapping_roundtrip():
    original = new_expense(
        amount_cents=2000,
        category=Category.ENTRY,
        note="guest list",
        created_at=datetime(2026, 1, 2, 3, 4, 5, 6, tzinfo=timezone.utc),
        expense_id="door",
    )
    restored = expense_from_mapping(original.to_dict())
    assert restored == original


def test_expense_mapping_rejects_an_unknown_category():
    payload = new_expense(
        amount_cents=100,
        category=Category.OTHER,
        expense_id="misc",
    ).to_dict()
    payload["category"] = "wardrobe"
    with pytest.raises(ExpenseError, match="Unknown category"):
        expense_from_mapping(payload)
