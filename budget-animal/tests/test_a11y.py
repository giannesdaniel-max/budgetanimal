"""WCAG AA contrast, tap targets, and labels for icon-only controls."""

from __future__ import annotations

from pathlib import Path

from budget_animal.i18n import STRINGS
from budget_animal.theme import (
    DARK_PALETTE,
    LIGHT_PALETTE,
    TAP_MIN,
    contrast_ratio,
)

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "budget_animal" / "app.py").read_text(encoding="utf-8")

TEXT_PAIRS = (
    ("text", "bg"),
    ("text", "surface"),
    ("text", "raised"),
    ("text", "nav"),
    ("muted", "bg"),
    ("muted", "surface"),
    ("muted", "raised"),
    ("muted", "nav"),
    ("on_primary", "primary"),
    ("positive", "bg"),
    ("positive", "surface"),
    ("warning", "bg"),
    ("warning", "surface"),
    ("negative", "bg"),
    ("negative", "surface"),
    ("primary_ink", "bg"),
    ("primary_ink", "surface"),
    ("primary_ink", "raised"),
)


def test_tap_target_minimum_is_44():
    assert TAP_MIN >= 44


def test_palettes_meet_wcag_aa_for_text_and_buttons():
    for palette in (LIGHT_PALETTE, DARK_PALETTE):
        for foreground, background in TEXT_PAIRS:
            ratio = contrast_ratio(getattr(palette, foreground), getattr(palette, background))
            assert ratio >= 4.5, (
                f"{palette.mode} {foreground} on {background} is {ratio:.2f}, needs 4.5"
            )
        link_ratio = contrast_ratio(palette.link, palette.bg)
        assert link_ratio >= 4.5, f"{palette.mode} link on bg is {link_ratio:.2f}"
        focus_ratio = contrast_ratio(palette.focus, palette.surface)
        assert focus_ratio >= 3.0, f"{palette.mode} focus on surface is {focus_ratio:.2f}"


def test_icon_only_buttons_have_labels_and_44px_targets():
    assert "def _icon_button" in APP
    assert "width=TAP_MIN" in APP
    assert "height=TAP_MIN" in APP
    assert "ft.Semantics(" in APP
    assert 'tooltip=self._t("remove_named"' in APP
    assert 'tooltip=self._t("move_up")' in APP
    assert 'tooltip=self._t("move_down")' in APP
    assert 'tooltip=self._t("edit")' in APP
    assert 'tooltip=self._t("delete")' in APP
    assert "swatch_named" in APP
    assert "width=36" in APP
    assert STRINGS["en"]["swatch_named"]
    assert STRINGS["el"]["swatch_named"]


def test_light_status_colors_moved_only_enough_for_contrast():
    assert LIGHT_PALETTE.primary == "#9EDC8A"
    assert LIGHT_PALETTE.bg == "#FBE6D2"
    assert LIGHT_PALETTE.on_primary == "#1B2A12"
    assert DARK_PALETTE.primary == "#C9E887"
    assert DARK_PALETTE.negative == "#F58691"
