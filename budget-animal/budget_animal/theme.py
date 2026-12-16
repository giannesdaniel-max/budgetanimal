"""Dark neon theme for a night out.

Colors live here so the screens stay consistent when later milestones add
parties and groups. Category colors themselves are stored with each category.
"""

from __future__ import annotations

import flet as ft

from budget_animal.limits import LimitLevel

BG = "#07060B"
SURFACE = "#14121C"
LINE = "#322B40"
TEXT = "#F7F4FF"
MUTED = "#A79FBE"
PINK = "#FF2E97"
CYAN = "#3DFFF3"
LIME = "#D6FF4A"
MINT = "#7CFFB2"
AMBER = "#FFC14D"
VIOLET = "#C9A6FF"
INK = "#10281C"
OVER = "#FF4D6A"

COLOR_SWATCHES: tuple[str, ...] = (
    CYAN,
    PINK,
    AMBER,
    LIME,
    VIOLET,
    "#7AA2FF",
    "#FF8A3D",
    OVER,
)

LEVEL_COLOR = {
    LimitLevel.OK: MINT,
    LimitLevel.NEAR: AMBER,
    LimitLevel.OVER: OVER,
    LimitLevel.NONE: TEXT,
}


def nightlife_theme() -> ft.Theme:
    return ft.Theme(
        color_scheme=ft.ColorScheme(
            primary=MINT,
            on_primary=INK,
            secondary=CYAN,
            on_secondary=INK,
            tertiary=LIME,
            on_tertiary=INK,
            surface=BG,
            on_surface=TEXT,
            on_surface_variant=MUTED,
            outline=LINE,
            error="#FF5C7A",
        ),
        scaffold_bgcolor=BG,
        navigation_bar_theme=ft.NavigationBarTheme(
            bgcolor="#100E18",
            indicator_color=ft.Colors.with_opacity(0.28, MINT),
            elevation=0,
            height=64,
            label_text_style=ft.TextStyle(
                size=10,
                weight=ft.FontWeight.W_600,
                letter_spacing=0,
            ),
        ),
    )
