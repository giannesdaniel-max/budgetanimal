"""Share-card layouts, outcome comments, and the no-money rule."""

from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from PIL import Image

from budget_animal.card import (
    HEIGHT,
    LAYOUTS,
    WIDTH,
    CounterLine,
    assert_share_safe,
    next_layout,
    render_story_card,
    story_card_lines,
)
from budget_animal.comments import (
    EL_BY_OUTCOME,
    EL_COMMENTS,
    EL_COMMENTS_BEFORE,
    EN_BY_OUTCOME,
    EN_COMMENTS,
    EN_COMMENTS_BEFORE,
    OUTCOMES,
    comment_for,
    recap_outcome,
)
from budget_animal.models import SpendingCategory, new_expense
from budget_animal.recap import build_recap
from budget_animal.theme import DARK, LIGHT

_MONEY_MARKERS = (
    "€",
    "$",
    "£",
    "¥",
    "EUR",
    "USD",
    "GBP",
    "JPY",
    "ευρώ",
    "dollar",
    "pound",
)
_BLOCKED_AMOUNTS = (
    "€12",
    "EUR 12",
    "12 euros",
    "Spent 40.00 tonight",
    "$40",
    "USD 15",
    "20 dollars",
    "£9",
    "GBP 8",
    "11 pounds",
    "¥1000",
    "JPY 500",
    "₹250",
    "INR 250",
    "CHF 30",
    "12,50",
    "CAD 18",
    "paid in pesos",
)
_ALLOWED_CARD_TEXT = (
    "55%",
    "15 JUN 2026",
    "15 ΙΟΥΝ 2026",
    "Beer  ×2",
    "COUNTS",
    "Night-out mix",
    "The night stayed inside the budget.",
)


def _night_recap(*, language: str = "en", spent: int = 1800, limit: int | None = 4000, month_spent: int | None = None, month_limit: int | None = None, quiet: bool = False):
    night = date(2026, 6, 15)
    categories = [
        SpendingCategory("drinks", "Drinks", "🍸", "#1E7F78", 0, "night"),
        SpendingCategory("entry", "Entry", "🎟️", "#B8326E", 1, "night"),
        SpendingCategory("taxi", "Taxi", "🚕", "#9A6A00", 2, "night"),
    ]
    expenses = []
    if not quiet:
        expenses = [
            new_expense(amount_cents=spent, category_id="drinks", created_at=datetime(2026, 6, 15, 22, tzinfo=timezone.utc), night_date=night, expense_id="a"),
            new_expense(amount_cents=800, category_id="entry", created_at=datetime(2026, 6, 15, 21, tzinfo=timezone.utc), night_date=night, expense_id="b"),
            new_expense(amount_cents=700, category_id="taxi", created_at=datetime(2026, 6, 15, 23, tzinfo=timezone.utc), night_date=night, expense_id="c"),
        ]
    return build_recap(
        expenses=expenses,
        categories=categories,
        night=night,
        limit_cents=limit,
        language=language,
        month_spent_cents=month_spent,
        month_limit_cents=month_limit,
    )


def test_comment_pools_grew_and_cover_every_outcome():
    assert len(EN_COMMENTS) >= EN_COMMENTS_BEFORE + 40
    assert len(EL_COMMENTS) >= EL_COMMENTS_BEFORE + 40
    assert set(EN_BY_OUTCOME) == set(OUTCOMES)
    assert set(EL_BY_OUTCOME) == set(OUTCOMES)
    for outcome in OUTCOMES:
        assert EN_BY_OUTCOME[outcome]
        assert EL_BY_OUTCOME[outcome]
        assert comment_for(0, "en", outcome=outcome) == EN_BY_OUTCOME[outcome][0]
        assert comment_for(0, "el", outcome=outcome) == EL_BY_OUTCOME[outcome][0]


def test_recap_outcome_picks_the_matching_bank():
    assert recap_outcome(total_cents=0, limit_cents=4000) == "quiet"
    assert recap_outcome(total_cents=1000, limit_cents=4000) == "under"
    assert recap_outcome(total_cents=3200, limit_cents=4000) == "close"
    assert recap_outcome(total_cents=4000, limit_cents=4000) == "over"
    assert recap_outcome(total_cents=1000, limit_cents=4000, month_spent_cents=9000, month_limit_cents=10000) == "month"
    recap = _night_recap(spent=500, limit=4000)
    assert recap.outcome == "under"
    quiet = _night_recap(quiet=True)
    assert quiet.outcome == "quiet"
    assert quiet.comment in EL_BY_OUTCOME["quiet"] or quiet.comment in EN_BY_OUTCOME["quiet"]


@pytest.mark.parametrize("language", ["en", "el"])
@pytest.mark.parametrize("mode", [LIGHT, DARK])
@pytest.mark.parametrize("layout", list(LAYOUTS))
def test_every_card_variant_hides_money(tmp_path: Path, language: str, mode: str, layout: str):
    recap = _night_recap(language=language)
    counters = (CounterLine("🍺", "Beer", 2),)
    lines = story_card_lines(recap, language=language, counters=counters, layout=layout)
    assert_share_safe(lines)
    blob = " ".join(lines)
    for marker in _MONEY_MARKERS:
        assert marker not in blob
    path = render_story_card(
        recap,
        tmp_path / f"{language}-{mode}-{layout}.png",
        language=language,
        counters=counters,
        mode=mode,
        layout=layout,
    )
    image = Image.open(path)
    assert image.size == (WIDTH, HEIGHT)
    assert image.getpixel((10, 8)) != image.getpixel((10, 40))


def test_layout_cycle_and_money_guard(tmp_path: Path):
    assert next_layout("classic") == "poster"
    assert next_layout("poster") == "ribbon"
    assert next_layout("ribbon") == "classic"
    recap = _night_recap()
    with pytest.raises(ValueError, match="money"):
        render_story_card(
            recap.__class__(
                night=recap.night,
                total_cents=recap.total_cents,
                limit_cents=recap.limit_cents,
                slices=recap.slices,
                title_en=recap.title_en,
                title_el=recap.title_el,
                comment="Spent 40.00 tonight",
            ),
            tmp_path / "bad.png",
            layout="poster",
        )
    with pytest.raises(ValueError, match="money"):
        assert_share_safe(["€12"])
    with pytest.raises(ValueError, match="money"):
        assert_share_safe(["$40"])


@pytest.mark.parametrize("line", _BLOCKED_AMOUNTS)
def test_share_guard_blocks_common_currencies(line: str):
    with pytest.raises(ValueError, match="money"):
        assert_share_safe([line])


@pytest.mark.parametrize("line", _ALLOWED_CARD_TEXT)
def test_share_guard_allows_percents_dates_and_counts(line: str):
    assert_share_safe([line])


def test_comment_pools_stay_clear_of_every_currency():
    assert_share_safe(list(EN_COMMENTS) + list(EL_COMMENTS))
