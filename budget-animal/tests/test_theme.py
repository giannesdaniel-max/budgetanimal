"""Theme switching, preference persistence, category color mapping, share-card safety."""

from __future__ import annotations

import asyncio
import json
from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageFont

from budget_animal.card import (
    HEIGHT,
    WIDTH,
    _font_for,
    assert_share_safe,
    needs_fallback_font,
    render_story_card,
)
from budget_animal.display import story_date_label
from budget_animal.models import SpendingCategory, default_categories, new_expense
from budget_animal.paths import ui_prefs_path
from budget_animal.prefs import load_ui_prefs, save_ui_prefs
from budget_animal.recap import build_recap
from budget_animal.repository import JsonFileBudgetRepository
from budget_animal.theme import (
    DARK,
    DARK_PALETTE,
    LIGHT,
    LIGHT_PALETTE,
    canonical_category_color,
    display_category_color,
    resolve_mode,
)


def test_default_categories_use_the_new_canonical_swatches():
    colors = [category.color for category in default_categories()]
    assert colors == ["#1E7F78", "#B8326E", "#9A6A00", "#3F55B8", "#7A45B8"]


def test_old_neon_defaults_map_and_custom_colors_stay():
    assert canonical_category_color("#3DFFF3") == "#1E7F78"
    assert canonical_category_color("#FF2E97") == "#B8326E"
    assert canonical_category_color("#C9A6FF") == "#7A45B8"
    assert canonical_category_color("#112233") == "#112233"
    assert display_category_color("#1E7F78", LIGHT) == "#1E7F78"
    assert display_category_color("#1E7F78", DARK) == "#A0DAD1"
    assert display_category_color("#3DFFF3", DARK) == "#A0DAD1"
    assert display_category_color("#112233", DARK) == "#112233"


def test_theme_choice_persists_beside_language(tmp_path: Path):
    store = tmp_path / "expenses.json"
    assert load_ui_prefs(store) == {"language": "en", "theme": LIGHT}
    save_ui_prefs(store, language="el", theme=DARK)
    save_ui_prefs(store, language="en")
    loaded = load_ui_prefs(store)
    assert loaded["language"] == "en"
    assert loaded["theme"] == DARK
    payload = json.loads(ui_prefs_path(store).read_text(encoding="utf-8"))
    assert payload["theme"] == "dark"
    assert resolve_mode("DARK") == DARK
    assert resolve_mode("nope") == LIGHT


def test_saved_neon_category_colors_are_rewritten(tmp_path: Path):
    path = tmp_path / "expenses.json"
    path.write_text(
        json.dumps(
            {
                "version": 4,
                "categories": [
                    {
                        "id": "drinks",
                        "name": "Drinks",
                        "emoji": "🍸",
                        "color": "#3DFFF3",
                        "position": 0,
                        "kind": "night",
                        "archived": False,
                    },
                    {
                        "id": "custom",
                        "name": "Custom",
                        "emoji": "⭐",
                        "color": "#112233",
                        "position": 1,
                        "kind": "daily",
                        "archived": False,
                    },
                ],
                "expenses": [],
                "settings": {"night_limit_cents": None, "month_limit_cents": None},
                "night_plans": [],
            }
        ),
        encoding="utf-8",
    )

    async def scenario():
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        return await repo.list_categories()

    categories = {item.id: item for item in asyncio.run(scenario())}
    assert categories["drinks"].color == "#1E7F78"
    assert categories["custom"].color == "#112233"
    saved = json.loads(path.read_text(encoding="utf-8"))
    by_id = {item["id"]: item["color"] for item in saved["categories"]}
    assert by_id["drinks"] == "#1E7F78"
    assert by_id["custom"] == "#112233"


def _recap():
    night = date(2026, 6, 15)
    categories = [SpendingCategory("drinks", "Drinks", "🍸", "#1E7F78", 0, "night")]
    expenses = [
        new_expense(
            amount_cents=1500,
            category_id="drinks",
            created_at=datetime(2026, 6, 15, 22, tzinfo=timezone.utc),
            night_date=night,
            expense_id="a",
        )
    ]
    return build_recap(
        expenses=expenses,
        categories=categories,
        night=night,
        limit_cents=4000,
        language="en",
    )


@pytest.mark.parametrize("mode, bar", [(LIGHT, (158, 220, 138)), (DARK, (201, 232, 135))])
def test_share_card_follows_theme_and_never_shows_money(tmp_path: Path, mode: str, bar: tuple[int, int, int]):
    recap = _recap()
    path = render_story_card(recap, tmp_path / f"{mode}.png", mode=mode)
    image = Image.open(path)
    assert image.size == (WIDTH, HEIGHT)
    assert image.getpixel((10, 8)) == bar
    expected_bg = (251, 230, 210) if mode == LIGHT else (23, 18, 31)
    assert image.getpixel((10, 40)) == expected_bg
    with pytest.raises(ValueError, match="money"):
        assert_share_safe(["€12.00"])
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
            mode=mode,
        )


def _glyph_bytes(font: ImageFont.ImageFont, char: str) -> bytes:
    image = Image.new("L", (96, 96), 255)
    draw = ImageDraw.Draw(image)
    draw.text((8, 8), char, font=font, fill=0)
    return image.tobytes()


def test_greek_share_card_renders_without_missing_glyphs(tmp_path: Path):
    night = date(2026, 12, 28)
    recap = build_recap(
        expenses=[
            new_expense(
                amount_cents=1500,
                category_id="drinks",
                created_at=datetime(2026, 12, 28, 22, tzinfo=timezone.utc),
                night_date=night,
                expense_id="g1",
            ),
            new_expense(
                amount_cents=800,
                category_id="taxi",
                created_at=datetime(2026, 12, 29, 2, tzinfo=timezone.utc),
                night_date=night,
                expense_id="g2",
            ),
        ],
        categories=default_categories(),
        night=night,
        limit_cents=5000,
        language="el",
    )
    path = render_story_card(recap, tmp_path / "greek.png", language="el", mode=LIGHT)
    image = Image.open(path)
    assert image.size == (WIDTH, HEIGHT)

    samples = (
        recap.title_el,
        recap.comment,
        story_date_label(night, "el"),
        "ΜΕΤΡΗΘΗΚΑΝ",
    )
    nunito = ImageFont.truetype(
        str(Path(__file__).resolve().parents[1] / "assets" / "fonts" / "Nunito-Bold.ttf"),
        size=54,
    )
    missing = "\uFFFF"
    saw_greek = False
    for sample in samples:
        assert needs_fallback_font(sample)
        font = _font_for(sample, 54, bold=True)
        for char in sample:
            if not char.isalpha():
                continue
            saw_greek = True
            assert _glyph_bytes(font, char) != _glyph_bytes(font, missing)
    assert saw_greek
    # The bundled Nunito still lacks most Greek letters; the card must not use it for those strings.
    assert _glyph_bytes(nunito, "ξ") == _glyph_bytes(nunito, missing)
    assert not needs_fallback_font("Night-out mix")
    assert_share_safe(list(samples))


def test_palette_status_colors_stay_distinct_from_category_paint():
    assert LIGHT_PALETTE.positive != LIGHT_PALETTE.category[0]
    assert DARK_PALETTE.negative == "#F58691"
    assert LIGHT_PALETTE.on_primary == "#1B2A12"
