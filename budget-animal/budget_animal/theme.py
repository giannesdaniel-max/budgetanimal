"""Peach & Pistachio (light) and Grape Soda (dark) palettes.

Category colors are stored as canonical swatches. Display maps those swatches
to the active mode so a teal dot stays readable on peach and on grape.
"""

from __future__ import annotations

from dataclasses import dataclass

import flet as ft

from budget_animal.limits import LimitLevel

LIGHT = "light"
DARK = "dark"
MODES = (LIGHT, DARK)

# Old nightlife defaults. Existing stores still hold these hex values.
OLD_NEON_SWATCHES: tuple[str, ...] = (
    "#3DFFF3",
    "#FF2E97",
    "#FFC14D",
    "#D6FF4A",
    "#C9A6FF",
    "#7AA2FF",
    "#FF8A3D",
    "#FF4D6A",
)

# Canonical stored colors (light-mode values). Index matches the picker.
CANONICAL_SWATCHES: tuple[str, ...] = (
    "#1E7F78",
    "#B8326E",
    "#9A6A00",
    "#3F55B8",
    "#7A45B8",
    "#C45C26",
    "#2F6B4F",
    "#A33B5C",
)

LIGHT_CATEGORY_COLORS: tuple[str, ...] = CANONICAL_SWATCHES
DARK_CATEGORY_COLORS: tuple[str, ...] = (
    "#A0DAD1",
    "#F5B2C9",
    "#F5DBA4",
    "#C4CBF5",
    "#D9C4F5",
    "#F0B48A",
    "#B7D9C4",
    "#F0B4C4",
)

_SWATCH_INDEX: dict[str, int] = {}
for _index, _canonical in enumerate(CANONICAL_SWATCHES):
    _SWATCH_INDEX[_canonical] = _index
    _SWATCH_INDEX[DARK_CATEGORY_COLORS[_index]] = _index
    _SWATCH_INDEX[OLD_NEON_SWATCHES[_index]] = _index


def normalize_hex(value: str) -> str:
    raw = (value or "").strip()
    if not raw.startswith("#"):
        raw = f"#{raw}"
    return raw.upper()


def swatch_index(color: str) -> int | None:
    return _SWATCH_INDEX.get(normalize_hex(color))


def canonical_category_color(color: str) -> str:
    """Map an old neon default onto the new stored swatch. Leave custom colors."""

    index = swatch_index(color)
    if index is None:
        return normalize_hex(color)
    return CANONICAL_SWATCHES[index]


def display_category_color(color: str, mode: str) -> str:
    """Theme-aware paint for a stored category color."""

    index = swatch_index(color)
    if index is None:
        return normalize_hex(color)
    palette = DARK_CATEGORY_COLORS if mode == DARK else LIGHT_CATEGORY_COLORS
    return palette[index]


def migrate_category_colors(colors: list[str]) -> tuple[list[str], bool]:
    migrated = [canonical_category_color(color) for color in colors]
    return migrated, migrated != [normalize_hex(color) for color in colors]


# Kept so older imports still resolve. New screens use Palette.swatches.
COLOR_SWATCHES: tuple[str, ...] = CANONICAL_SWATCHES


@dataclass(frozen=True, slots=True)
class Palette:
    mode: str
    bg: str
    surface: str
    raised: str
    line: str
    text: str
    muted: str
    primary: str
    on_primary: str
    accent: str
    positive: str
    warning: str
    negative: str
    nav: str
    track: str
    category: tuple[str, ...]
    primary_ink: str
    focus: str

    @property
    def swatches(self) -> tuple[str, ...]:
        return self.category

    @property
    def level_color(self) -> dict[LimitLevel, str]:
        return {
            LimitLevel.OK: self.positive,
            LimitLevel.NEAR: self.warning,
            LimitLevel.OVER: self.negative,
            LimitLevel.NONE: self.text,
        }

    def paint(self, stored: str) -> str:
        return display_category_color(stored, self.mode)

    @property
    def link(self) -> str:
        """Readable action text. Pistachio is too pale on peach."""

        return self.primary if self.mode == DARK else self.positive


LIGHT_PALETTE = Palette(
    mode=LIGHT,
    bg="#FBE6D2",
    surface="#FFF9F2",
    raised="#F3D6BC",
    line="#E2C3A6",
    text="#2A2233",
    muted="#665C6E",
    primary="#9EDC8A",
    on_primary="#1B2A12",
    accent="#FF7A59",
    positive="#196E49",
    warning="#885100",
    negative="#AF3043",
    nav="#F6DCC4",
    track="#E8CDB4",
    category=LIGHT_CATEGORY_COLORS,
    primary_ink="#2F6B28",
    focus="#2F6B28",
)

DARK_PALETTE = Palette(
    mode=DARK,
    bg="#17121F",
    surface="#221A2E",
    raised="#2D2339",
    line="#3B2F4A",
    text="#F8F1FF",
    muted="#B7A9C9",
    primary="#C9E887",
    on_primary="#1A2208",
    accent="#F5A4BD",
    positive="#91D7B4",
    warning="#F5D17F",
    negative="#F58691",
    nav="#1C1626",
    track="#3B2F4A",
    category=DARK_CATEGORY_COLORS,
    primary_ink="#C9E887",
    focus="#C9E887",
)


def palette_for(mode: str) -> Palette:
    return DARK_PALETTE if mode == DARK else LIGHT_PALETTE


def resolve_mode(value: object) -> str:
    text = str(value or "").strip().lower()
    return DARK if text == DARK else LIGHT


# Type, space, and radius scales used by the screens.
TYPE_DISPLAY = 32
TYPE_TITLE = 22
TYPE_BODY = 16
TYPE_SMALL = 14
TYPE_CAPTION = 13
SPACE_XS = 4
SPACE_SM = 8
SPACE_MD = 12
SPACE_LG = 16
SPACE_XL = 24
RADIUS_SM = 12
RADIUS_MD = 16
RADIUS_LG = 20
FONT_FAMILY = "Nunito"
TAP_MIN = 44


def _channel(value: int) -> float:
    scaled = value / 255
    if scaled <= 0.04045:
        return scaled / 12.92
    return ((scaled + 0.055) / 1.055) ** 2.4


def relative_luminance(color: str) -> float:
    raw = normalize_hex(color).removeprefix("#")
    red, green, blue = int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16)
    return 0.2126 * _channel(red) + 0.7152 * _channel(green) + 0.0722 * _channel(blue)


def contrast_ratio(foreground: str, background: str) -> float:
    """WCAG contrast ratio between two hex colors."""

    lighter = max(relative_luminance(foreground), relative_luminance(background))
    darker = min(relative_luminance(foreground), relative_luminance(background))
    return (lighter + 0.05) / (darker + 0.05)


def app_theme(palette: Palette) -> ft.Theme:
    return ft.Theme(
        font_family=FONT_FAMILY,
        color_scheme=ft.ColorScheme(
            primary=palette.primary,
            on_primary=palette.on_primary,
            secondary=palette.accent,
            on_secondary=palette.text,
            tertiary=palette.positive,
            on_tertiary=palette.on_primary,
            surface=palette.bg,
            on_surface=palette.text,
            on_surface_variant=palette.muted,
            outline=palette.line,
            error=palette.negative,
        ),
        scaffold_bgcolor=palette.bg,
        navigation_bar_theme=ft.NavigationBarTheme(
            bgcolor=palette.nav,
            indicator_color=ft.Colors.with_opacity(0.35, palette.primary),
            elevation=0,
            height=64,
            label_text_style=ft.TextStyle(
                size=12,
                weight=ft.FontWeight.W_600,
                letter_spacing=0,
                font_family=FONT_FAMILY,
                color=palette.text,
            ),
        ),
    )


def nightlife_theme() -> ft.Theme:
    """Compatibility alias. The app now uses Peach & Pistachio or Grape Soda."""

    return app_theme(DARK_PALETTE)
