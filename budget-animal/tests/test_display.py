from datetime import date, datetime, time, timezone

from budget_animal.display import (
    format_clock,
    group_by_night,
    logged_on_this_night,
    month_label,
    night_heading,
    night_possessive,
    rounds_label,
)
from budget_animal.models import Expense, new_expense


def _expense(expense_id: str, night: date, hour: int = 22) -> Expense:
    return new_expense(
        amount_cents=1000,
        category_id="drinks",
        created_at=datetime(night.year, night.month, night.day, hour, 0, tzinfo=timezone.utc),
        night_date=night,
        expense_id=expense_id,
    )


def test_rounds_label():
    assert rounds_label(0) == "Nothing logged yet"
    assert rounds_label(1) == "1 expense"
    assert rounds_label(4) == "4 expenses"


def test_format_clock_uses_the_given_zone():
    when = datetime(2026, 6, 15, 23, 5, tzinfo=timezone.utc)
    assert format_clock(when, tz=timezone.utc) == "23:05"


def test_night_headings_are_english():
    tonight = date(2026, 6, 15)
    assert night_heading(tonight, tonight=tonight) == "Tonight"
    assert night_heading(date(2026, 6, 14), tonight=tonight) == "Last night"
    assert night_heading(date(2026, 6, 13), tonight=tonight) == "Sat 13 Jun"
    assert night_possessive(tonight, tonight=tonight) == "tonight's"
    assert month_label(2026, 12) == "Dec 2026"


def test_group_by_night_keeps_newest_first_inside_the_night():
    tonight = date(2026, 6, 15)
    expenses = [
        _expense("late", tonight, 23),
        _expense("early", tonight, 20),
        _expense("previous", date(2026, 6, 14), 22),
    ]
    groups = group_by_night(expenses)
    assert [night for night, _items in groups] == [tonight, date(2026, 6, 14)]
    assert [item.id for item in groups[0][1]] == ["late", "early"]


def test_a_round_moved_to_another_night_is_not_logged_on_that_night():
    expense = new_expense(
        amount_cents=1000,
        category_id="drinks",
        created_at=datetime(2026, 6, 16, 18, 0, tzinfo=timezone.utc),
        night_date=date(2026, 6, 13),
        expense_id="moved",
    )
    assert logged_on_this_night(expense, night_end=time(6, 0), tz=timezone.utc) is False
