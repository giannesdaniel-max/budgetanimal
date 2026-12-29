"""A night recap uses only night-out categories. Money stays off the share card."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from budget_animal.comments import comment_for, recap_outcome
from budget_animal.kinds import NIGHT
from budget_animal.models import Expense, SpendingCategory


@dataclass(frozen=True, slots=True)
class Slice:
    category_id: str
    name: str
    emoji: str
    color: str
    cents: int
    percent: int


@dataclass(frozen=True, slots=True)
class NightRecap:
    night: date
    total_cents: int
    limit_cents: int | None
    slices: tuple[Slice, ...]
    title_en: str
    title_el: str
    comment: str
    outcome: str = "under"


def night_slices(
    expenses: list[Expense],
    categories: list[SpendingCategory],
    night: date,
) -> tuple[Slice, ...]:
    by_id = {category.id: category for category in categories}
    totals: dict[str, int] = {}
    for expense in expenses:
        category = by_id.get(expense.category_id)
        if expense.night_date != night or category is None or category.kind != NIGHT:
            continue
        totals[expense.category_id] = totals.get(expense.category_id, 0) + expense.amount_cents
    total = sum(totals.values())
    slices: list[Slice] = []
    for category in categories:
        cents = totals.get(category.id, 0)
        if cents <= 0:
            continue
        percent = round(100 * cents / total) if total else 0
        slices.append(
            Slice(
                category_id=category.id,
                name=category.name,
                emoji=category.emoji,
                color=category.color,
                cents=cents,
                percent=percent,
            )
        )
    return tuple(slices)


def personality(slices: tuple[Slice, ...]) -> tuple[str, str]:
    """A title from the mix. No amounts, no encouragement."""

    if not slices:
        return "Quiet night", "Ήσυχη νύχτα"
    top = max(slices, key=lambda item: item.cents)
    ids = {item.category_id for item in slices}
    if top.category_id == "taxi" and top.percent >= 40:
        return "The ride home", "Η επιστροφή"
    if top.category_id == "entry" and top.percent >= 35:
        return "Cover charge", "Η είσοδος"
    if top.category_id == "drinks" and top.percent >= 50:
        return "Night-out mix", "Μείγμα εξόδου"
    if "drinks" in ids and "taxi" in ids and "entry" in ids:
        return "Full circuit", "Πλήρης κύκλος"
    if "drinks" in ids and "taxi" in ids:
        return "There and back", "Πήγαινε-έλα"
    return "Mixed night", "Ανάμεικτη νύχτα"


def build_recap(
    *,
    expenses: list[Expense],
    categories: list[SpendingCategory],
    night: date,
    limit_cents: int | None,
    language: str,
    month_spent_cents: int | None = None,
    month_limit_cents: int | None = None,
) -> NightRecap:
    slices = night_slices(expenses, categories, night)
    title_en, title_el = personality(slices)
    total_cents = sum(item.cents for item in slices)
    outcome = recap_outcome(
        total_cents=total_cents,
        limit_cents=limit_cents,
        month_spent_cents=month_spent_cents,
        month_limit_cents=month_limit_cents,
    )
    return NightRecap(
        night=night,
        total_cents=total_cents,
        limit_cents=limit_cents,
        slices=slices,
        title_en=title_en,
        title_el=title_el,
        comment=comment_for(night.toordinal(), language, outcome=outcome),
        outcome=outcome,
    )


def card_lines(recap: NightRecap, *, language: str) -> list[str]:
    """Text that is allowed on the share card. No euro amounts."""

    title = recap.title_el if language == "el" else recap.title_en
    lines = [
        "BUDGET ANIMAL",
        recap.night.isoformat(),
        title,
        recap.comment,
    ]
    for item in recap.slices:
        lines.append(f"{item.emoji} {item.name} {item.percent}%")
    return lines
