"""Monthly spending trends, category mix, and night-out versus daily totals.

Night-out and daily follow each category's stored kind. Amounts stay in
integer cents. Different currencies are never added together. This module
does not read or write the store.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date

from budget_animal.kinds import DAILY, NIGHT
from budget_animal.models import Expense, SpendingCategory, format_eur
from budget_animal.months import previous_month, shift_month
from budget_animal.pacing import category_share

# The current store keeps one unit and does not save a currency on each round.
APP_CURRENCY = "EUR"
TREND_MONTHS = 6
UNKNOWN_CATEGORY_ID = ""


@dataclass(frozen=True, slots=True)
class MonthTotal:
    year: int
    month: int
    spent_cents: int
    night_cents: int
    daily_cents: int


@dataclass(frozen=True, slots=True)
class CategorySpend:
    category_id: str
    name: str
    emoji: str
    color: str
    kind: str
    spent_cents: int
    percent: int
    archived: bool


@dataclass(frozen=True, slots=True)
class KindSplit:
    night_cents: int
    daily_cents: int
    night_percent: int
    daily_percent: int


@dataclass(frozen=True, slots=True)
class InsightsSnapshot:
    year: int
    month: int
    currency: str
    currencies: tuple[str, ...]
    spent_cents: int
    previous_cents: int
    trend: tuple[MonthTotal, ...]
    categories: tuple[CategorySpend, ...]
    split: KindSplit
    has_any_expenses: bool
    mixed_currencies: bool


def expense_currency(expense: object, default: str = APP_CURRENCY) -> str:
    """Currency on the expense when present, otherwise the app's stored unit."""

    raw = getattr(expense, "currency", None)
    if isinstance(raw, str):
        cleaned = raw.strip().upper()
        if cleaned:
            return cleaned
    return default


def category_kind(category: SpendingCategory | None) -> str:
    """Night-out when the category says so. Missing categories count as daily."""

    if category is None:
        return DAILY
    return NIGHT if category.kind == NIGHT else DAILY


def currencies_in(expenses: Iterable[object], *, default: str = APP_CURRENCY) -> tuple[str, ...]:
    found: list[str] = []
    seen: set[str] = set()
    for expense in expenses:
        code = expense_currency(expense, default)
        if code in seen:
            continue
        seen.add(code)
        found.append(code)
    if not found:
        return (default,)
    if default in seen:
        found.remove(default)
        found.insert(0, default)
    return tuple(found)


def format_insight_amount(cents: int, currency: str = APP_CURRENCY) -> str:
    """Format cents for the Insights screen. EUR keeps the app's euro style."""

    code = (currency or APP_CURRENCY).strip().upper() or APP_CURRENCY
    if code == "EUR":
        return format_eur(cents)
    if isinstance(cents, bool) or not isinstance(cents, int):
        raise TypeError("Amount must be a whole number of cents.")
    sign = "-" if cents < 0 else ""
    whole, remainder = divmod(abs(cents), 100)
    if remainder == 0:
        return f"{sign}{code} {whole}"
    return f"{sign}{code} {whole}.{remainder:02d}"


def month_window(year: int, month: int, *, count: int = TREND_MONTHS) -> tuple[tuple[int, int], ...]:
    """``count`` months ending at ``year``/``month``, oldest first."""

    span = max(count, 1)
    start_year, start_month = shift_month(year, month, 1 - span)
    months: list[tuple[int, int]] = []
    cursor_year, cursor_month = start_year, start_month
    for _ in range(span):
        months.append((cursor_year, cursor_month))
        cursor_year, cursor_month = shift_month(cursor_year, cursor_month, 1)
    return tuple(months)


def clamp_view_month(year: int, month: int, today: date) -> tuple[int, int]:
    """Keep the viewed month on a real calendar month, and not after today."""

    if month < 1 or month > 12:
        year, month = today.year, today.month
    if (year, month) > (today.year, today.month):
        return today.year, today.month
    return year, month


def build_insights(
    expenses: Sequence[Expense],
    categories: Sequence[SpendingCategory],
    *,
    year: int,
    month: int,
    today: date,
    currency: str | None = None,
    default_currency: str = APP_CURRENCY,
    trend_months: int = TREND_MONTHS,
    unknown_name: str = "Unknown",
) -> InsightsSnapshot:
    """Totals for one month and currency. Other currencies stay in their own bucket."""

    view_year, view_month = clamp_view_month(year, month, today)
    codes = currencies_in(expenses, default=default_currency)
    chosen = (currency or "").strip().upper()
    if chosen not in codes:
        chosen = codes[0]

    by_id = {category.id: category for category in categories}
    in_currency = [expense for expense in expenses if expense_currency(expense, default_currency) == chosen]

    trend = tuple(
        _month_total(in_currency, by_id, item_year, item_month)
        for item_year, item_month in month_window(view_year, view_month, count=trend_months)
    )
    current = next(item for item in trend if item.year == view_year and item.month == view_month)
    prev_year, prev_month = previous_month(view_year, view_month)
    previous = _month_total(in_currency, by_id, prev_year, prev_month)

    breakdown = _category_breakdown(
        in_currency,
        categories,
        by_id,
        view_year,
        view_month,
        current.spent_cents,
        unknown_name=unknown_name,
    )
    split = KindSplit(
        night_cents=current.night_cents,
        daily_cents=current.daily_cents,
        night_percent=category_share(current.night_cents, current.spent_cents),
        daily_percent=category_share(current.daily_cents, current.spent_cents),
    )
    return InsightsSnapshot(
        year=view_year,
        month=view_month,
        currency=chosen,
        currencies=codes,
        spent_cents=current.spent_cents,
        previous_cents=previous.spent_cents,
        trend=trend,
        categories=breakdown,
        split=split,
        has_any_expenses=bool(expenses),
        mixed_currencies=len(codes) > 1,
    )


def share_safe_insight_lines(snapshot: InsightsSnapshot, *, language: str = "en") -> tuple[str, ...]:
    """Percent-only lines. Amounts stay off anything meant to leave the app."""

    greek = language == "el"
    night = "Νυχτερινή έξοδος" if greek else "Nights out"
    daily = "Καθημερινά" if greek else "Daily"
    lines = [
        f"{night} {snapshot.split.night_percent}%",
        f"{daily} {snapshot.split.daily_percent}%",
    ]
    for item in snapshot.categories:
        lines.append(f"{item.name} {item.percent}%")
    return tuple(lines)


def _month_total(
    expenses: Sequence[Expense],
    by_id: dict[str, SpendingCategory],
    year: int,
    month: int,
) -> MonthTotal:
    spent = 0
    night = 0
    daily = 0
    for expense in expenses:
        if expense.night_date.year != year or expense.night_date.month != month:
            continue
        spent += expense.amount_cents
        if category_kind(by_id.get(expense.category_id)) == NIGHT:
            night += expense.amount_cents
        else:
            daily += expense.amount_cents
    return MonthTotal(year=year, month=month, spent_cents=spent, night_cents=night, daily_cents=daily)


def _category_breakdown(
    expenses: Sequence[Expense],
    categories: Sequence[SpendingCategory],
    by_id: dict[str, SpendingCategory],
    year: int,
    month: int,
    month_total: int,
    *,
    unknown_name: str,
) -> tuple[CategorySpend, ...]:
    totals: dict[str, int] = {}
    for expense in expenses:
        if expense.night_date.year != year or expense.night_date.month != month:
            continue
        totals[expense.category_id] = totals.get(expense.category_id, 0) + expense.amount_cents

    rows: list[CategorySpend] = []
    seen: set[str] = set()
    ordered = sorted(categories, key=lambda item: (item.position, item.name, item.id))
    for category in ordered:
        cents = totals.get(category.id, 0)
        if cents <= 0:
            continue
        seen.add(category.id)
        rows.append(
            CategorySpend(
                category_id=category.id,
                name=category.name,
                emoji=category.emoji,
                color=category.color,
                kind=category_kind(category),
                spent_cents=cents,
                percent=category_share(cents, month_total),
                archived=category.archived,
            )
        )
    leftover = [
        (category_id, cents)
        for category_id, cents in totals.items()
        if category_id not in seen and cents > 0
    ]
    leftover.sort(key=lambda item: (-item[1], item[0]))
    for category_id, cents in leftover:
        rows.append(
            CategorySpend(
                category_id=category_id or UNKNOWN_CATEGORY_ID,
                name=unknown_name,
                emoji="",
                color="",
                kind=DAILY,
                spent_cents=cents,
                percent=category_share(cents, month_total),
                archived=False,
            )
        )
    rows.sort(key=lambda item: (-item.spent_cents, item.name, item.category_id))
    return tuple(rows)


def trend_peak(trend: Sequence[MonthTotal]) -> int:
    return max((item.spent_cents for item in trend), default=0)
