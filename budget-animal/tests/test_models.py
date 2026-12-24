from datetime import date, datetime, time, timezone

import pytest

from budget_animal.models import (
    QUICK_AMOUNT_EUROS,
    ExpenseError,
    default_categories,
    expense_from_mapping,
    format_eur,
    new_category,
    new_expense,
    night_date_for,
    parse_amount_to_cents,
    parse_clock,
    parse_iso_date,
    parse_limit_to_cents,
)


def test_default_categories_keep_the_original_ids():
    assert [category.id for category in default_categories()] == [
        "drinks",
        "entry",
        "taxi",
        "food",
        "other",
    ]


def test_quick_amounts_are_whole_euros():
    assert QUICK_AMOUNT_EUROS == (5, 8, 10, 15, 20)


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


def test_blank_limit_means_no_limit():
    assert parse_limit_to_cents("  ") is None
    assert parse_limit_to_cents("€") is None
    assert parse_limit_to_cents("80") == 8000


def test_format_eur_drops_zero_cents():
    assert format_eur(0) == "€0"
    assert format_eur(1000) == "€10"
    assert format_eur(1050) == "€10.50"
    assert format_eur(5) == "€0.05"
    assert format_eur(-1050) == "-€10.50"


def test_clock_and_date_parsing():
    assert parse_clock("6:00") == time(6, 0)
    assert parse_clock("06:05") == time(6, 5)
    assert parse_iso_date("2026-12-13") == date(2026, 12, 13)
    with pytest.raises(ExpenseError):
        parse_clock("25:00")
    with pytest.raises(ExpenseError):
        parse_iso_date("13/12/2026")


def test_two_am_belongs_to_the_previous_evening():
    zone = timezone.utc
    assert night_date_for(datetime(2026, 12, 17, 2, 0, tzinfo=zone), time(6, 0), zone) == date(
        2026, 12, 16
    )
    assert night_date_for(datetime(2026, 12, 17, 6, 0, tzinfo=zone), time(6, 0), zone) == date(
        2026, 12, 17
    )
    assert night_date_for(datetime(2026, 12, 16, 22, 0, tzinfo=zone), time(6, 0), zone) == date(
        2026, 12, 16
    )
    assert night_date_for(datetime(2026, 12, 17, 3, 30, tzinfo=zone), time(4, 0), zone) == date(
        2026, 12, 16
    )
    assert night_date_for(datetime(2026, 12, 1, 2, 0, tzinfo=zone), time(6, 0), zone) == date(
        2026, 11, 30
    )


def test_new_expense_uses_an_explicit_night_and_strips_the_note():
    expense = new_expense(
        amount_cents=1500,
        category_id="taxi",
        note="  home  ",
        created_at=datetime(2026, 12, 17, 1, 30, tzinfo=timezone.utc),
        night_date=date(2026, 12, 16),
        expense_id="ride-1",
    )
    assert expense.id == "ride-1"
    assert expense.note == "home"
    assert expense.night_date == date(2026, 12, 16)
    assert expense.category_id == "taxi"


def test_new_expense_computes_the_night_when_it_is_omitted():
    expense = new_expense(
        amount_cents=500,
        category_id="drinks",
        created_at=datetime(2026, 12, 17, 2, 0, tzinfo=timezone.utc),
        night_end=time(6, 0),
        tz=timezone.utc,
        expense_id="beer",
    )
    assert expense.night_date == date(2026, 12, 16)


def test_new_expense_rejects_an_empty_or_huge_amount_and_a_long_note():
    with pytest.raises(ExpenseError):
        new_expense(amount_cents=0, category_id="food", expense_id="x", night_date=date(2026, 1, 1))
    with pytest.raises(ExpenseError):
        new_expense(
            amount_cents=1_000_000,
            category_id="food",
            expense_id="x",
            night_date=date(2026, 1, 1),
        )
    with pytest.raises(ExpenseError):
        new_expense(
            amount_cents=100,
            category_id="food",
            note="x" * 141,
            expense_id="x",
            night_date=date(2026, 1, 1),
        )


def test_expense_mapping_roundtrip():
    original = new_expense(
        amount_cents=2000,
        category_id="entry",
        note="guest list",
        created_at=datetime(2026, 1, 2, 3, 4, 5, 6, tzinfo=timezone.utc),
        night_date=date(2026, 1, 1),
        expense_id="door",
    )
    restored = expense_from_mapping(original.to_dict())
    assert restored == original


def test_category_name_and_emoji_are_required():
    created = new_category(name=" Shots ", emoji="🥃", color="#aabbcc", position=0, category_id="shots")
    assert created.name == "Shots"
    assert created.color == "#AABBCC"
    remapped = new_category(name="Shots", emoji="🥃", color="#ff2e97", position=0, category_id="shots")
    assert remapped.color == "#B8326E"
    with pytest.raises(ExpenseError):
        new_category(name="  ", emoji="🥃", color="#AABBCC", position=0)
    with pytest.raises(ExpenseError):
        new_category(name="Shots", emoji="", color="#AABBCC", position=0)
