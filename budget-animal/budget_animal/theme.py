"""Dark neon theme for a night out.

Colors live here so the screens stay consistent when later milestones add
limits, parties, and groups.
"""

from __future__ import annotations

import flet as ft

from budget_animal.models import Category

BG = "#07060B"
SURFACE = "#14121C"
LINE = "#322B40"
TEXT = "#F7F4FF"
MUTED = "#A79FBE"
PINK = "#FF2E97"
CYAN = "#3DFFF3"
LIME = "#D6FF4A"
AMBER = "#FFC14D"
VIOLET = "#C9A6FF"
INK = "#140810"

CATEGORY_COLOR: dict[Category, str] = {
    Category.DRINKS: CYAN,
    Category.ENTRY: PINK,
    Category.TAXI: AMBER,
    Category.FOOD: LIME,
    Category.OTHER: VIOLET,
}

CATEGORY_ICON: dict[Category, str] = {
    Category.DRINKS: ft.Icons.LOCAL_BAR,
    Category.ENTRY: ft.Icons.CONFIRMATION_NUMBER,
    Category.TAXI: ft.Icons.LOCAL_TAXI,
    Category.FOOD: ft.Icons.RESTAURANT,
    Category.OTHER: ft.Icons.BOLT,
}

# Longer names for tooltips. The tiles themselves stay short enough to tap.
CATEGORY_HINT: dict[Category, str] = {
    Category.DRINKS: "Drinks",
    Category.ENTRY: "Entry / tickets",
    Category.TAXI: "Taxi / transport",
    Category.FOOD: "Food",
    Category.OTHER: "Other",
}


def nightlife_theme() -> ft.Theme:
    return ft.Theme(
        color_scheme=ft.ColorScheme(
            primary=PINK,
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
            indicator_color=ft.Colors.with_opacity(0.28, PINK),
            elevation=0,
            height=68,
            label_text_style=ft.TextStyle(
                size=12,
                weight=ft.FontWeight.W_600,
                letter_spacing=0.3,
            ),
        ),
    )
