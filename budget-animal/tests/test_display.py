from datetime import date, datetime, timezone

import pytest

from budget_animal.display import (
    day_heading,
    format_clock,
    group_by_local_day,
    rounds_label,
)
from budget_animal.models import Category, Expense, new_expense


def _expense(expense_id: str, hour: int, minute: int = 0, *, day: int = 15) -> Expense:
    return new_expense(
        amount_cents=1000,
        category=Category.DRINKS,
        created_at=datetime(2026, 6, day, hour, minute, tzinfo=timezone.utc),
        expense_id=expense_id,
    )


def test_rounds_label():
    assert rounds_label(0) == "Nothing logged yet"
    assert rounds_label(1) == "1 round"
    assert rounds_label(4) == "4 rounds"


def test_format_clock_uses_the_given_zone():
    when = datetime(2026, 6, 15, 23, 5, tzinfo=timezone.utc)
    assert format_clock(when, tz=timezone.utc) == "23:05"


def test_day_heading_is_english_regardless_of_locale():
    today = date(2026, 6, 15)
    assert day_heading(today, today=today) == "Today"
    assert day_heading(date(2026, 6, 14), today=today) == "Yesterday"
    assert day_heading(date(2026, 6, 13), today=today) == "Sat 13 Jun"


def test_group_by_local_day_keeps_newest_first_inside_the_day():
    now = datetime(2026, 6, 15, 23, 40, tzinfo=timezone.utc)
    expenses = [
        _expense("late", 23, 30),
        _expense("early", 20, 0),
        _expense("previous", 22, 0, day=14),
    ]
    groups = group_by_local_day(expenses, now=now)
    assert [day for day, _items in groups] == [date(2026, 6, 15), date(2026, 6, 14)]
    assert [item.id for item in groups[0][1]] == ["late", "early"]
    assert day_heading(groups[0][0], today=now.date()) == "Today"
    assert day_heading(groups[1][0], today=now.date()) == "Yesterday"


def test_group_by_local_day_requires_an_aware_clock():
    with pytest.raises(ValueError):
        group_by_local_day([], now=datetime(2026, 6, 15, 23, 0))
