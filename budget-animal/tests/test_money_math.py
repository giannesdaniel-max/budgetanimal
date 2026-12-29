"""Limits, month rollover, DST, rounding, and multi-currency display."""

from __future__ import annotations

import asyncio
from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

import pytest

from budget_animal.display import format_clock
from budget_animal.kinds import DAILY, NIGHT, default_entry_date, last_night_date
from budget_animal.ledger import Ledger
from budget_animal.limits import LimitCrossing, LimitLevel, bar_fraction, limit_crossing, limit_level
from budget_animal.models import (
    ExpenseError,
    Settings,
    format_eur,
    night_date_for,
    parse_amount_to_cents,
)
from budget_animal.money import (
    format_eur_locale,
    format_money,
    limit_progress_cents,
    major_to_minor,
    percent_of,
    round_half_up,
    split_minor,
)
from budget_animal.months import month_end, month_key, previous_month, shift_month
from budget_animal.pacing import category_share, month_pace
from budget_animal.repository import InMemoryBudgetRepository

ATHENS = ZoneInfo("Europe/Athens")
NEW_YORK = ZoneInfo("America/New_York")


def _run(coro):
    return asyncio.run(coro)


def test_limit_bands_use_integer_eighty_percent():
    # 80% of 1 cent is 0.8, so 1 cent is already over; 0 stays OK until a spend.
    assert limit_level(0, 1) == LimitLevel.OK
    assert limit_level(1, 1) == LimitLevel.OVER
    # 80% of 5 is 4. spent * 10 >= limit * 8 → 40 >= 40.
    assert limit_level(3, 5) == LimitLevel.OK
    assert limit_level(4, 5) == LimitLevel.NEAR
    assert limit_level(5, 5) == LimitLevel.OVER
    assert limit_crossing(3, 4, 5) == LimitCrossing.NEAR
    assert limit_crossing(4, 5, 5) == LimitCrossing.OVER
    assert bar_fraction(1, 3) == pytest.approx(1 / 3)
    level, remaining = limit_progress_cents(1250, 1000)
    assert level == LimitLevel.OVER
    assert remaining == -250
    assert limit_progress_cents(100, None) == (LimitLevel.NONE, None)


def test_month_rollover_helpers_and_ledger_comparison():
    assert shift_month(2026, 12, 1) == (2027, 1)
    assert shift_month(2026, 1, -1) == (2025, 12)
    assert previous_month(2027, 1) == (2026, 12)
    assert month_end(2026, 2) == date(2026, 2, 28)
    assert month_end(2024, 2) == date(2024, 2, 29)
    assert month_end(2026, 12) == date(2026, 12, 31)
    assert month_key(2026, 1) == "2026-01"

    async def scenario() -> None:
        ledger = Ledger(InMemoryBudgetRepository(), tz=timezone.utc)
        await ledger.log(
            category_id="food",
            amount_cents=1000,
            night_date=date(2026, 12, 31),
            created_at=datetime(2026, 12, 31, 18, 0, tzinfo=timezone.utc),
            now=datetime(2026, 12, 31, 18, 0, tzinfo=timezone.utc),
            expense_id="nye",
        )
        await ledger.log(
            category_id="food",
            amount_cents=400,
            night_date=date(2027, 1, 1),
            created_at=datetime(2027, 1, 1, 10, 0, tzinfo=timezone.utc),
            now=datetime(2027, 1, 1, 10, 0, tzinfo=timezone.utc),
            expense_id="nyd",
        )
        current, previous = await ledger.month_comparison(
            now=datetime(2027, 1, 1, 10, 0, tzinfo=timezone.utc),
            year=2027,
            month=1,
        )
        assert current == 400
        assert previous == 1000
        pace = await ledger.pace(
            now=datetime(2027, 1, 1, 10, 0, tzinfo=timezone.utc),
            year=2026,
            month=12,
        )
        assert pace.day == 31
        assert pace.days_in_month == 31
        assert pace.spent_cents == 1000

    _run(scenario())


def test_athens_dst_spring_forward_and_fall_back():
    # 2026-03-29 03:00 clocks jump to 04:00 in Athens. 01:30 is still 29 March.
    before = datetime(2026, 3, 29, 0, 30, tzinfo=timezone.utc)  # 02:30 EET
    after = datetime(2026, 3, 29, 1, 30, tzinfo=timezone.utc)  # 04:30 EEST
    assert before.astimezone(ATHENS).hour == 2
    assert after.astimezone(ATHENS).hour == 4
    assert default_entry_date(DAILY, before, ATHENS) == date(2026, 3, 29)
    assert default_entry_date(NIGHT, before, ATHENS) == date(2026, 3, 28)
    # Noon local on the DST day is 09:00 UTC after the jump (EEST, UTC+3).
    noonish = datetime(2026, 3, 29, 9, 0, tzinfo=timezone.utc)
    assert noonish.astimezone(ATHENS).hour == 12
    assert default_entry_date(NIGHT, noonish, ATHENS) == date(2026, 3, 29)

    # Fall back: 2026-10-25 04:00 EEST becomes 03:00 EET.
    fall_utc = datetime(2026, 10, 25, 1, 30, tzinfo=timezone.utc)
    local = fall_utc.astimezone(ATHENS)
    assert local.date() == date(2026, 10, 25)
    assert last_night_date(fall_utc, ATHENS) == date(2026, 10, 24)
    assert format_clock(fall_utc, tz=ATHENS) == local.strftime("%H:%M")


def test_new_york_dst_and_legacy_night_end_across_the_gap():
    # US spring forward 2026-03-08. 02:30 local does not exist; 07:30 UTC is 03:30 EDT.
    jumped = datetime(2026, 3, 8, 7, 30, tzinfo=timezone.utc)
    assert jumped.astimezone(NEW_YORK).hour == 3
    # 03:30 is still before the legacy 06:00 night end, so it belongs to 7 March.
    assert night_date_for(jumped, time(6, 0), NEW_YORK) == date(2026, 3, 7)
    morning = datetime(2026, 3, 8, 10, 30, tzinfo=timezone.utc)  # 06:30 EDT
    assert morning.astimezone(NEW_YORK).hour == 6
    assert night_date_for(morning, time(6, 0), NEW_YORK) == date(2026, 3, 8)
    late = datetime(2026, 3, 8, 6, 30, tzinfo=timezone.utc)  # 01:30 EST, before the gap
    assert late.astimezone(NEW_YORK).hour == 1
    assert night_date_for(late, time(6, 0), NEW_YORK) == date(2026, 3, 7)

    # Month boundary: 2026-01-01 00:30 Athens is still 2025-12-31 in UTC.
    athens_new_year = datetime(2025, 12, 31, 22, 30, tzinfo=timezone.utc)
    assert athens_new_year.astimezone(ATHENS).date() == date(2026, 1, 1)
    assert default_entry_date(DAILY, athens_new_year, ATHENS) == date(2026, 1, 1)
    assert default_entry_date(DAILY, athens_new_year, timezone.utc) == date(2025, 12, 31)


def test_ledger_month_limit_warns_across_a_local_month_boundary():
    async def scenario() -> None:
        ledger = Ledger(InMemoryBudgetRepository(), tz=ATHENS)
        await ledger.save_settings(Settings(night_limit_cents=None, month_limit_cents=1000))
        first = await ledger.log(
            category_id="food",
            amount_cents=800,
            night_date=date(2026, 1, 31),
            created_at=datetime(2026, 1, 31, 20, 0, tzinfo=timezone.utc),
            now=datetime(2026, 1, 31, 20, 0, tzinfo=timezone.utc),
            expense_id="jan",
        )
        assert first.warnings[0].crossing == LimitCrossing.NEAR
        second = await ledger.log(
            category_id="food",
            amount_cents=800,
            night_date=date(2026, 2, 1),
            created_at=datetime(2026, 2, 1, 10, 0, tzinfo=timezone.utc),
            now=datetime(2026, 2, 1, 10, 0, tzinfo=timezone.utc),
            expense_id="feb",
        )
        assert second.warnings[0].crossing == LimitCrossing.NEAR
        assert second.warnings[0].month == 2
        home_jan = await ledger.home(
            now=datetime(2026, 2, 1, 10, 0, tzinfo=timezone.utc),
            year=2026,
            month=1,
        )
        home_feb = await ledger.home(
            now=datetime(2026, 2, 1, 10, 0, tzinfo=timezone.utc),
            year=2026,
            month=2,
        )
        assert home_jan.month_progress.spent_cents == 800
        assert home_feb.month_progress.spent_cents == 800

    _run(scenario())


def test_rounding_half_up_and_split_remainder():
    assert round_half_up("1.225", 2) == round_half_up("1.23", 2)
    assert str(round_half_up("1.225", 2)) == "1.23"
    assert str(round_half_up("1.224", 2)) == "1.22"
    assert str(round_half_up("2.5", 0)) == "3"
    assert major_to_minor("12.345", "EUR") == 1235
    assert major_to_minor("12.344", "EUR") == 1234
    assert major_to_minor("1200.4", "JPY") == 1200
    assert major_to_minor("1200.5", "JPY") == 1201
    assert split_minor(1000, 3) == [334, 333, 333]
    assert sum(split_minor(1000, 3)) == 1000
    assert split_minor(1, 4) == [1, 0, 0, 0]
    assert parse_amount_to_cents("10,50") == 1050
    with pytest.raises(ExpenseError):
        parse_amount_to_cents("10.555")
    assert percent_of(1, 3) == 33
    assert percent_of(2, 3) == 67
    assert category_share(1, 3) == 33
    pace = month_pace(today=date(2026, 2, 1), spent_cents=0, limit_cents=1000)
    assert pace.expected_cents == 1000 * 1 // 28
    leap = month_pace(today=date(2024, 2, 29), spent_cents=2900, limit_cents=2900)
    assert leap.days_in_month == 29
    assert leap.daily_allowance_cents == 0


def test_multi_currency_display_formatting():
    assert format_eur(1050) == "€10.50"
    assert format_eur_locale(1050, "en") == "€10.50"
    assert format_eur_locale(1050, "el") == "10,50 €"
    assert format_money(123456, currency="EUR", language="en") == "€1,234.56"
    assert format_money(123456, currency="EUR", language="el") == "1.234,56 €"
    assert format_money(123456, currency="USD", language="en") == "$1,234.56"
    assert format_money(123456, currency="GBP", language="en") == "£1,234.56"
    assert format_money(1200, currency="JPY", language="en") == "¥1,200"
    assert format_money(1200, currency="JPY", language="el") == "1.200 ¥"
    assert format_money(-50, currency="USD", language="en") == "-$0.50"
    assert format_money(199, currency="CHF", language="el") == "1,99 CHF"
    with pytest.raises(ExpenseError):
        format_money(100, currency="XXX")


def test_daily_allowance_on_month_end_and_negative_remaining():
    last = month_pace(today=date(2026, 4, 30), spent_cents=900, limit_cents=1000)
    assert last.remaining_days == 1
    assert last.daily_allowance_cents == 100
    over = month_pace(today=date(2026, 4, 30), spent_cents=1200, limit_cents=1000)
    assert over.remaining_cents == -200
    assert over.daily_allowance_cents == 0
    assert over.level == LimitLevel.OVER
