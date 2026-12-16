"""Import the UI modules so a broken screen fails before anyone launches the app."""

from budget_animal.app import main
from budget_animal.theme import COLOR_SWATCHES, LIME, MINT, nightlife_theme


def test_app_entrypoint_is_callable():
    assert callable(main)


def test_theme_uses_the_neon_primary():
    theme = nightlife_theme()
    assert theme.color_scheme is not None
    assert theme.color_scheme.primary == MINT
    assert LIME in COLOR_SWATCHES
