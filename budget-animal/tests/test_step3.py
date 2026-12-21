"""Night versus daily, counters, recap, share card, and the morning reminder."""

import asyncio
import json
from dataclasses import replace
from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from PIL import Image

from budget_animal.card import CounterLine, HEIGHT, WIDTH, render_story_card
from budget_animal.comments import EL_COMMENTS, EN_COMMENTS, comment_for
from budget_animal.kinds import DAILY, NIGHT, chip_label, default_entry_date, infer_kind, last_night_date
from budget_animal.ledger import Ledger
from budget_animal.limits import LimitLevel
from budget_animal.models import Expense, ExpenseError, Settings, SpendingCategory
from budget_animal.recap import build_recap, card_lines, personality
from budget_animal.reminders import can_schedule_on, notification_id, reminder_moment
from budget_animal.repository import InMemoryBudgetRepository, JsonFileBudgetRepository

_BANNED = (
    "another round",
    "one more",
    "drink more",
    "have another",
    "keep it up",
    "well done",
    "good job",
    "you earned",
    "streak",
    "cheers to",
    "μπράβο",
    "συνέχισε",
)


def _run(coro):
    return asyncio.run(coro)


def test_infer_kind_keeps_nightlife_and_leaves_the_shops_daily():
    assert infer_kind("drinks", "Drinks") == NIGHT
    assert infer_kind("shots", "Shots") == NIGHT
    assert infer_kind("club", "Club") == NIGHT
    assert infer_kind("custom", "Taxi home") == NIGHT
    assert infer_kind("food", "Food") == DAILY
    assert infer_kind("custom", "Supermarket") == DAILY
    assert infer_kind("other", "Other") == DAILY


def test_date_chip_defaults():
    morning = datetime(2026, 12, 17, 9, 0, tzinfo=timezone.utc)
    evening = datetime(2026, 12, 17, 19, 0, tzinfo=timezone.utc)
    assert default_entry_date(NIGHT, morning, timezone.utc) == date(2026, 12, 16)
    assert default_entry_date(NIGHT, evening, timezone.utc) == date(2026, 12, 17)
    assert default_entry_date(DAILY, morning, timezone.utc) == date(2026, 12, 17)
    today = date(2026, 12, 17)
    assert chip_label(NIGHT, date(2026, 12, 16), today) == "Last night"
    assert chip_label(NIGHT, today, today) == "Tonight"
    assert chip_label(DAILY, today, today) == "Today"
    assert last_night_date(evening, timezone.utc) == date(2026, 12, 16)


def test_daily_spend_stays_out_of_the_night_and_inside_the_month():
    async def scenario() -> None:
        ledger = Ledger(InMemoryBudgetRepository(), tz=timezone.utc)
        await ledger.save_settings(Settings(night_limit_cents=1000, month_limit_cents=20_000))
        moment = datetime(2026, 6, 15, 21, 0, tzinfo=timezone.utc)
        shop = await ledger.log(
            category_id="food",
            amount_cents=2500,
            created_at=moment,
            now=moment,
            expense_id="shop",
        )
        assert shop.warnings == ()
        assert shop.expense.night_date == date(2026, 6, 15)
        night = await ledger.night_progress(date(2026, 6, 15))
        assert night.spent_cents == 0
        assert night.level == LimitLevel.OK
        home = await ledger.home(now=moment)
        assert home.month_progress.spent_cents == 2500
        assert home.night.spent_cents == 0
        drinks = await ledger.log(
            category_id="drinks",
            amount_cents=800,
            created_at=moment,
            now=moment,
            night_date=date(2026, 6, 15),
            expense_id="glass",
        )
        assert drinks.warnings[0].scope == "night"
        assert drinks.warnings[0].spent_cents == 800
        home = await ledger.home(now=moment)
        assert home.night.spent_cents == 800
        assert home.month_progress.spent_cents == 3300

    _run(scenario())


def test_renaming_does_not_flip_kind_unless_asked():
    async def scenario() -> None:
        ledger = Ledger(InMemoryBudgetRepository(), tz=timezone.utc)
        await ledger.update_category("drinks", name="Milk", emoji="🥛", color="#3DFFF3")
        drinks = next(item for item in await ledger.categories() if item.id == "drinks")
        assert drinks.kind == NIGHT
        await ledger.update_category("drinks", name="Milk", emoji="🥛", color="#3DFFF3", kind=DAILY)
        drinks = next(item for item in await ledger.categories() if item.id == "drinks")
        assert drinks.kind == DAILY
        created = await ledger.add_category(name="Supermarket", emoji="🛒", color="#D6FF4A")
        assert created.kind == DAILY
        shots = await ledger.add_category(name="Shots", emoji="🥃", color="#FF2E97", kind=NIGHT)
        assert shots.kind == NIGHT

    _run(scenario())


def test_counters_stay_off_until_consent_and_can_be_deleted():
    async def scenario() -> None:
        ledger = Ledger(InMemoryBudgetRepository(), tz=timezone.utc)
        night = date(2026, 6, 15)
        with pytest.raises(ExpenseError, match="off"):
            await ledger.bump_counter("beer", night)
        await ledger.consent_counters()
        beer = await ledger.add_counter_type(name="Beer", emoji="🍺")
        assert await ledger.bump_counter(beer.id, night) == 1
        assert await ledger.bump_counter(beer.id, night) == 2
        tallies = await ledger.counters_for(night)
        assert tallies == [(beer, 2)]
        await ledger.set_counters_enabled(False, delete_data=False)
        with pytest.raises(ExpenseError, match="off"):
            await ledger.bump_counter(beer.id, night)
        assert await ledger.list_counter_types()
        await ledger.set_counters_enabled(True)
        await ledger.set_counters_enabled(False, delete_data=True)
        assert await ledger.list_counter_types() == []
        assert await ledger.counters_for(night) == []

    _run(scenario())


def test_comments_roast_without_encouragement():
    assert len(EN_COMMENTS) >= 30
    assert len(EL_COMMENTS) >= 30
    assert len(EN_COMMENTS) == len(EL_COMMENTS)
    blob = " ".join(EN_COMMENTS + EL_COMMENTS).casefold()
    for phrase in _BANNED:
        assert phrase not in blob
    assert comment_for(0, "en") == EN_COMMENTS[0]
    assert comment_for(0, "el") == EL_COMMENTS[0]
    assert comment_for(len(EN_COMMENTS), "en") == EN_COMMENTS[0]


def test_recap_skips_daily_categories_and_the_card_has_no_money():
    night = date(2026, 6, 15)
    categories = [
        SpendingCategory("drinks", "Drinks", "🍸", "#3DFFF3", 0, NIGHT),
        SpendingCategory("taxi", "Taxi", "🚕", "#FFC14D", 1, NIGHT),
        SpendingCategory("food", "Food", "🍔", "#D6FF4A", 2, DAILY),
    ]
    expenses = [
        Expense("a", 600, "drinks", "", datetime(2026, 6, 15, 22, tzinfo=timezone.utc), night),
        Expense("b", 400, "taxi", "", datetime(2026, 6, 15, 23, tzinfo=timezone.utc), night),
        Expense("c", 9000, "food", "", datetime(2026, 6, 15, 18, tzinfo=timezone.utc), night),
    ]
    recap = build_recap(
        expenses=expenses,
        categories=categories,
        night=night,
        limit_cents=2000,
        language="en",
    )
    assert recap.total_cents == 1000
    assert {item.category_id for item in recap.slices} == {"drinks", "taxi"}
    assert recap.slices[0].percent == 60
    assert "€" not in recap.comment
    assert all("€" not in line for line in card_lines(recap, language="en"))
    assert personality(recap.slices)[0]


def test_story_card_is_a_vertical_png_without_euro_glyphs(tmp_path: Path):
    night = date(2026, 6, 15)
    categories = [SpendingCategory("drinks", "Drinks", "🍸", "#7CFFB2", 0, NIGHT)]
    expenses = [
        Expense("a", 500, "drinks", "", datetime(2026, 6, 15, 22, tzinfo=timezone.utc), night)
    ]
    recap = build_recap(
        expenses=expenses,
        categories=categories,
        night=night,
        limit_cents=2000,
        language="en",
    )
    path = render_story_card(
        recap,
        tmp_path / "card.png",
        counters=(CounterLine("🍺", "Beer", 2),),
    )
    image = Image.open(path)
    assert image.size == (WIDTH, HEIGHT)
    assert image.getpixel((10, 8)) == (124, 255, 178)
    with pytest.raises(ValueError, match="money"):
        render_story_card(replace(recap, comment="That was €40"), tmp_path / "nope.png")


def test_reminder_is_noon_the_next_day_and_mobile_only():
    night = date(2026, 6, 15)
    before = datetime(2026, 6, 16, 9, 0, tzinfo=timezone.utc)
    after = datetime(2026, 6, 16, 13, 0, tzinfo=timezone.utc)
    moment = reminder_moment(night, before, timezone.utc)
    assert moment == datetime(2026, 6, 16, 12, 0, tzinfo=timezone.utc)
    assert reminder_moment(night, after, timezone.utc) is None
    assert notification_id(night) == notification_id(night)
    assert can_schedule_on("android", web=False) is True
    assert can_schedule_on("ios", web=False) is True
    assert can_schedule_on("android", web=True) is False
    assert can_schedule_on("linux", web=False) is False
    assert can_schedule_on("windows", web=False) is False


def test_version_2_file_gains_kinds_and_drops_the_night_end_hour(tmp_path: Path):
    path = tmp_path / "expenses.json"
    path.write_text(
        json.dumps(
            {
                "version": 2,
                "categories": [
                    {
                        "id": "drinks",
                        "name": "Drinks",
                        "emoji": "🍸",
                        "color": "#3DFFF3",
                        "position": 0,
                        "archived": False,
                    },
                    {
                        "id": "shop",
                        "name": "Supermarket",
                        "emoji": "🛒",
                        "color": "#D6FF4A",
                        "position": 1,
                        "archived": False,
                    },
                ],
                "expenses": [],
                "settings": {
                    "night_limit_cents": 4000,
                    "month_limit_cents": None,
                    "night_end": "05:30",
                },
                "night_plans": [],
            }
        ),
        encoding="utf-8",
    )

    async def scenario():
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        return await repo.list_categories(), await repo.get_settings()

    categories, settings = _run(scenario())
    by_id = {item.id: item for item in categories}
    assert by_id["drinks"].kind == NIGHT
    assert by_id["shop"].kind == DAILY
    assert settings.night_limit_cents == 4000
    assert settings.counters_enabled is False
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["version"] == 4
    assert "night_end" not in payload["settings"]
    assert payload["counter_types"] == []
