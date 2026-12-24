"""Import the UI modules so a broken screen fails before anyone launches the app."""

from budget_animal.app import main
from budget_animal.theme import (
    CANONICAL_SWATCHES,
    DARK_PALETTE,
    LIGHT_PALETTE,
    app_theme,
    nightlife_theme,
)


def test_app_entrypoint_is_callable():
    assert callable(main)


def test_theme_uses_pistachio_and_grape_soda_primaries():
    light = app_theme(LIGHT_PALETTE)
    dark = app_theme(DARK_PALETTE)
    assert light.color_scheme is not None
    assert dark.color_scheme is not None
    assert light.color_scheme.primary == "#9EDC8A"
    assert dark.color_scheme.primary == "#C9E887"
    assert LIGHT_PALETTE.bg == "#FBE6D2"
    assert DARK_PALETTE.bg == "#17121F"
    assert CANONICAL_SWATCHES[0] == "#1E7F78"
    assert nightlife_theme().color_scheme is not None
