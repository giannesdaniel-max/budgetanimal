"""Insights totals, month windows, night/daily split, and currency buckets."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path

from budget_animal.card import assert_share_safe
from budget_animal.i18n import STRINGS
from budget_animal.insights import (
    APP_CURRENCY,
    build_insights,
    clamp_view_month,
    currencies_in,
    format_insight_amount,
    month_window,
    share_safe_insight_lines,
)
from budget_animal.insights_screen import insights_controls
from budget_animal.kinds import DAILY, NIGHT
from budget_animal.models import SpendingCategory, default_categories, new_expense
from budget_animal.repository import JsonFileBudgetRepository
from budget_animal.theme import DARK_PALETTE, LIGHT_PALETTE


TODAY = date(2026, 3, 15)


def _run(coro):
    return asyncio.run(coro)


def _expense(
    expense_id: str,
    *,
    cents: int,
    category: str,
    night: date,
    currency: str | None = None,
):
    expense = new_expense(
        amount_cents=cents,
        category_id=category,
        created_at=datetime(night.year, night.month, night.day, 22, tzinfo=timezone.utc),
        night_date=night,
        expense_id=expense_id,
    )
    if currency is None:
        return expense
    return _CurrencyExpense(expense, currency)


@dataclass(frozen=True, slots=True)
class _CurrencyExpense:
    inner: object
    currency: str

    @property
    def amount_cents(self) -> int:
        return self.inner.amount_cents  # type: ignore[attr-defined]

    @property
    def category_id(self) -> str:
        return self.inner.category_id  # type: ignore[attr-defined]

    @property
    def night_date(self) -> date:
        return self.inner.night_date  # type: ignore[attr-defined]


def _categories() -> list[SpendingCategory]:
    return default_categories()


def test_empty_log_has_zero_months_and_no_breakdown():
    snapshot = build_insights([], _categories(), year=2026, month=3, today=TODAY)
    assert snapshot.has_any_expenses is False
    assert snapshot.spent_cents == 0
    assert snapshot.previous_cents == 0
    assert snapshot.categories == ()
    assert snapshot.split.night_cents == 0
    assert snapshot.split.daily_cents == 0
    assert snapshot.currency == APP_CURRENCY
    assert snapshot.currencies == (APP_CURRENCY,)
    assert len(snapshot.trend) == 6
    assert all(item.spent_cents == 0 for item in snapshot.trend)
    assert snapshot.trend[0].year == 2025 and snapshot.trend[0].month == 10
    assert snapshot.trend[-1].year == 2026 and snapshot.trend[-1].month == 3


def test_month_window_rolls_from_january_into_the_previous_year():
    window = month_window(2026, 1, count=3)
    assert window == ((2025, 11), (2025, 12), (2026, 1))


def test_january_view_compares_with_december_of_the_year_before():
    expenses = [
        _expense("dec", cents=4000, category="food", night=date(2025, 12, 31)),
        _expense("jan", cents=1500, category="drinks", night=date(2026, 1, 1)),
    ]
    snapshot = build_insights(expenses, _categories(), year=2026, month=1, today=date(2026, 1, 20))
    assert snapshot.spent_cents == 1500
    assert snapshot.previous_cents == 4000
    assert snapshot.split.night_cents == 1500
    assert snapshot.split.daily_cents == 0
    trend_keys = [(item.year, item.month) for item in snapshot.trend]
    assert trend_keys[-2:] == [(2025, 12), (2026, 1)]
    december = next(item for item in snapshot.trend if item.month == 12)
    assert december.spent_cents == 4000
    assert december.daily_cents == 4000


def test_night_and_daily_follow_the_category_kind_not_the_name():
    categories = [
        SpendingCategory("drinks", "Soda", "🍸", "#1E7F78", 0, DAILY),
        SpendingCategory("food", "Late dinner", "🍔", "#3F55B8", 1, NIGHT),
        SpendingCategory("other", "Other", "⚡", "#7A45B8", 2, DAILY),
    ]
    expenses = [
        _expense("a", cents=2000, category="drinks", night=date(2026, 3, 2)),
        _expense("b", cents=3000, category="food", night=date(2026, 3, 3)),
        _expense("c", cents=500, category="other", night=date(2026, 3, 4)),
    ]
    snapshot = build_insights(expenses, categories, year=2026, month=3, today=TODAY)
    assert snapshot.spent_cents == 5500
    assert snapshot.split.night_cents == 3000
    assert snapshot.split.daily_cents == 2500
    assert snapshot.split.night_percent == 55
    assert snapshot.split.daily_percent == 45


def test_missing_category_counts_as_daily_and_shows_as_unknown():
    expenses = [_expense("gone", cents=1200, category="missing", night=date(2026, 3, 8))]
    snapshot = build_insights(
        expenses,
        _categories(),
        year=2026,
        month=3,
        today=TODAY,
        unknown_name="Unknown",
    )
    assert snapshot.split.daily_cents == 1200
    assert snapshot.split.night_cents == 0
    assert snapshot.categories[0].name == "Unknown"
    assert snapshot.categories[0].spent_cents == 1200


def test_archived_category_still_counts_in_the_month():
    categories = _categories()
    archived = SpendingCategory("taxi", "Taxi", "🚕", "#9A6A00", 2, NIGHT, archived=True)
    categories = [archived if item.id == "taxi" else item for item in categories]
    expenses = [_expense("ride", cents=1800, category="taxi", night=date(2026, 3, 9))]
    snapshot = build_insights(expenses, categories, year=2026, month=3, today=TODAY)
    assert snapshot.split.night_cents == 1800
    assert snapshot.categories[0].archived is True
    assert snapshot.categories[0].name == "Taxi"


def test_category_breakdown_is_only_the_viewed_month():
    expenses = [
        _expense("feb", cents=900, category="food", night=date(2026, 2, 28)),
        _expense("mar-food", cents=1100, category="food", night=date(2026, 3, 1)),
        _expense("mar-drink", cents=2200, category="drinks", night=date(2026, 3, 1)),
    ]
    snapshot = build_insights(expenses, _categories(), year=2026, month=3, today=TODAY)
    names = [item.name for item in snapshot.categories]
    assert names == ["Drinks", "Food"]
    assert snapshot.categories[0].percent == 67
    assert snapshot.categories[1].percent == 33
    assert snapshot.spent_cents == 3300


def test_future_month_is_clamped_to_today():
    assert clamp_view_month(2026, 4, TODAY) == (2026, 3)
    snapshot = build_insights([], _categories(), year=2026, month=8, today=TODAY)
    assert (snapshot.year, snapshot.month) == (2026, 3)


def test_mixed_currencies_are_not_added_together():
    expenses = [
        _expense("eur", cents=1000, category="food", night=date(2026, 3, 2), currency="EUR"),
        _expense("usd", cents=2500, category="food", night=date(2026, 3, 3), currency="USD"),
        _expense("usd2", cents=500, category="drinks", night=date(2026, 3, 4), currency="usd"),
    ]
    assert currencies_in(expenses) == ("EUR", "USD")
    euros = build_insights(expenses, _categories(), year=2026, month=3, today=TODAY, currency="EUR")
    dollars = build_insights(expenses, _categories(), year=2026, month=3, today=TODAY, currency="USD")
    assert euros.mixed_currencies is True
    assert euros.spent_cents == 1000
    assert euros.split.daily_cents == 1000
    assert dollars.spent_cents == 3000
    assert dollars.split.night_cents == 500
    assert dollars.split.daily_cents == 2500
    assert euros.spent_cents != dollars.spent_cents


def test_plain_store_expenses_use_the_app_currency():
    expenses = [_expense("plain", cents=700, category="food", night=date(2026, 3, 2))]
    snapshot = build_insights(expenses, _categories(), year=2026, month=3, today=TODAY)
    assert snapshot.currency == "EUR"
    assert snapshot.mixed_currencies is False
    assert snapshot.spent_cents == 700


def test_amount_format_keeps_euro_style_and_labels_other_currencies():
    assert format_insight_amount(1050, "EUR") == "€10.50"
    assert format_insight_amount(1000, "EUR") == "€10"
    assert format_insight_amount(1050, "USD") == "USD 10.50"
    assert format_insight_amount(2000, "GBP") == "GBP 20"


def test_share_safe_lines_have_percents_and_no_money():
    expenses = [
        _expense("n", cents=2000, category="drinks", night=date(2026, 3, 2)),
        _expense("d", cents=2000, category="food", night=date(2026, 3, 3)),
    ]
    snapshot = build_insights(expenses, _categories(), year=2026, month=3, today=TODAY)
    lines = list(share_safe_insight_lines(snapshot, language="en"))
    greek = list(share_safe_insight_lines(snapshot, language="el"))
    assert_share_safe(lines)
    assert_share_safe(greek)
    blob = " ".join(lines + greek)
    assert "€" not in blob
    assert "2000" not in blob
    assert "50%" in blob


def test_insights_copy_exists_in_english_and_greek():
    keys = [key for key in STRINGS["en"] if key.startswith("insights")]
    assert keys
    for key in keys:
        assert STRINGS["el"][key]
        assert STRINGS["en"][key]


def _texts(control) -> list[str]:
    found: list[str] = []
    value = getattr(control, "value", None)
    if isinstance(value, str) and value:
        found.append(value)
    content = getattr(control, "content", None)
    if isinstance(content, str) and content:
        found.append(content)
    elif content is not None and not isinstance(content, str):
        found.extend(_texts(content))
    for child in getattr(control, "controls", None) or []:
        found.extend(_texts(child))
    return found


def test_screen_builds_in_both_themes_and_shows_amounts_only_in_app():
    expenses = [
        _expense("n", cents=2000, category="drinks", night=date(2026, 3, 2)),
        _expense("d", cents=1000, category="food", night=date(2026, 2, 10)),
    ]
    snapshot = build_insights(expenses, _categories(), year=2026, month=3, today=TODAY)
    for palette, language in ((LIGHT_PALETTE, "en"), (DARK_PALETTE, "el")):
        controls = insights_controls(
            snapshot,
            palette=palette,
            language=language,
            can_go_next=False,
            on_prev=None,
            on_next=None,
            on_back=None,
        )
        blob = " ".join(text for control in controls for text in _texts(control))
        assert "€20" in blob
        if language == "en":
            assert "Insights" in blob
            assert "Nights out" in blob
        else:
            assert "Επισκόπηση" in blob
            assert "Νυχτερινή έξοδος" in blob


def test_empty_screen_uses_the_empty_copy():
    snapshot = build_insights([], _categories(), year=2026, month=3, today=TODAY)
    controls = insights_controls(
        snapshot,
        palette=LIGHT_PALETTE,
        language="en",
        can_go_next=False,
        on_prev=None,
        on_next=None,
        on_back=None,
    )
    blob = " ".join(text for control in controls for text in _texts(control))
    assert "Nothing logged yet" in blob
    assert "€" not in blob


def test_building_insights_does_not_rewrite_the_store(tmp_path: Path):
    path = tmp_path / "expenses.json"

    async def seed() -> None:
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        await repo.add_expense(_expense("keep", cents=1300, category="food", night=date(2026, 3, 4)))

    _run(seed())
    original = path.read_bytes()

    async def read_only() -> None:
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        expenses = await repo.list_expenses()
        categories = await repo.list_categories()
        build_insights(expenses, categories, year=2026, month=3, today=TODAY)

    _run(read_only())
    assert path.read_bytes() == original
