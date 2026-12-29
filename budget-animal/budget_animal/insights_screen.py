"""Insights screen. Amounts stay on this screen and never go to a share card."""

from __future__ import annotations

from collections.abc import Callable, Sequence

import flet as ft

from budget_animal.display import month_label
from budget_animal.i18n import t
from budget_animal.insights import (
    CategorySpend,
    InsightsSnapshot,
    MonthTotal,
    format_insight_amount,
    trend_peak,
)
from budget_animal.theme import (
    FONT_FAMILY,
    RADIUS_LG,
    RADIUS_MD,
    SPACE_MD,
    SPACE_SM,
    TYPE_BODY,
    TYPE_CAPTION,
    TYPE_DISPLAY,
    TYPE_SMALL,
    TYPE_TITLE,
    Palette,
)

ClickHandler = Callable[..., object]


def insights_controls(
    snapshot: InsightsSnapshot,
    *,
    palette: Palette,
    language: str,
    can_go_next: bool,
    on_prev: ClickHandler | None,
    on_next: ClickHandler | None,
    on_back: ClickHandler | None,
    on_currency: Callable[[str], ClickHandler] | None = None,
) -> list[ft.Control]:
    """Build the Insights screen from a snapshot. Does not touch storage."""

    money = lambda cents: format_insight_amount(cents, snapshot.currency)
    controls: list[ft.Control] = [
        ft.Text(
            t(language, "insights_title"),
            size=TYPE_TITLE,
            weight=ft.FontWeight.W_700,
            color=palette.text,
        ),
        _month_nav(
            snapshot,
            palette=palette,
            language=language,
            can_go_next=can_go_next,
            on_prev=on_prev,
            on_next=on_next,
        ),
    ]
    if snapshot.mixed_currencies:
        controls.append(
            ft.Text(
                t(language, "insights_currency_help"),
                size=TYPE_CAPTION,
                color=palette.muted,
            )
        )
        controls.append(_currency_row(snapshot, palette=palette, on_currency=on_currency))

    if not snapshot.has_any_expenses:
        controls.append(_card(palette, [ft.Text(t(language, "insights_empty"), size=TYPE_BODY, color=palette.muted)]))
        if on_back is not None:
            controls.append(_back_button(palette, language, on_back))
        return controls

    controls.append(_total_card(snapshot, palette=palette, language=language, money=money))
    controls.append(_trend_card(snapshot.trend, snapshot, palette=palette, language=language, money=money))
    controls.append(_category_card(snapshot.categories, palette=palette, language=language, money=money))
    controls.append(_split_card(snapshot, palette=palette, language=language, money=money))
    if on_back is not None:
        controls.append(_back_button(palette, language, on_back))
    return controls


def _month_nav(
    snapshot: InsightsSnapshot,
    *,
    palette: Palette,
    language: str,
    can_go_next: bool,
    on_prev: ClickHandler | None,
    on_next: ClickHandler | None,
) -> ft.Control:
    return ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            _text_button(t(language, "prev_month"), on_prev, palette),
            ft.Text(
                month_label(snapshot.year, snapshot.month, language),
                size=14,
                weight=ft.FontWeight.W_700,
                color=palette.text,
            ),
            _text_button(t(language, "next_month"), on_next if can_go_next else None, palette),
        ],
    )


def _currency_row(
    snapshot: InsightsSnapshot,
    *,
    palette: Palette,
    on_currency: Callable[[str], ClickHandler] | None,
) -> ft.Control:
    chips: list[ft.Control] = []
    for code in snapshot.currencies:
        selected = code == snapshot.currency
        chips.append(
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=12, vertical=6),
                border_radius=ft.BorderRadius.all(RADIUS_MD),
                bgcolor=palette.primary if selected else palette.raised,
                on_click=None if on_currency is None else on_currency(code),
                content=ft.Text(
                    code,
                    size=TYPE_CAPTION,
                    weight=ft.FontWeight.W_700,
                    color=palette.on_primary if selected else palette.text,
                ),
            )
        )
    return ft.Row(wrap=True, spacing=8, run_spacing=8, controls=chips)


def _total_card(
    snapshot: InsightsSnapshot,
    *,
    palette: Palette,
    language: str,
    money: Callable[[int], str],
) -> ft.Control:
    body: list[ft.Control] = [
        _kicker(month_label(snapshot.year, snapshot.month, language), palette),
        ft.Text(
            money(snapshot.spent_cents),
            style=ft.TextStyle(
                size=TYPE_DISPLAY,
                weight=ft.FontWeight.W_700,
                color=palette.text,
                font_family=FONT_FAMILY,
            ),
        ),
        ft.Text(_comparison_text(snapshot, language, money), size=TYPE_CAPTION, color=palette.muted),
    ]
    if snapshot.spent_cents == 0:
        body.append(ft.Text(t(language, "insights_month_empty"), size=TYPE_CAPTION, color=palette.muted))
    return _card(palette, body)


def _trend_card(
    trend: Sequence[MonthTotal],
    snapshot: InsightsSnapshot,
    *,
    palette: Palette,
    language: str,
    money: Callable[[int], str],
) -> ft.Control:
    peak = trend_peak(trend)
    rows: list[ft.Control] = [_kicker(t(language, "insights_trend"), palette)]
    for item in trend:
        selected = item.year == snapshot.year and item.month == snapshot.month
        fraction = 0 if peak <= 0 else item.spent_cents / peak
        rows.append(
            ft.Column(
                spacing=4,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(
                                month_label(item.year, item.month, language),
                                size=TYPE_CAPTION,
                                weight=ft.FontWeight.W_700 if selected else ft.FontWeight.W_500,
                                color=palette.text if selected else palette.muted,
                            ),
                            ft.Text(
                                money(item.spent_cents),
                                size=TYPE_CAPTION,
                                weight=ft.FontWeight.W_700,
                                color=palette.text,
                            ),
                        ],
                    ),
                    ft.ProgressBar(
                        value=fraction,
                        color=palette.primary if selected else palette.accent,
                        bgcolor=palette.track,
                        bar_height=8,
                    ),
                ],
            )
        )
    return _card(palette, rows)


def _category_card(
    rows: Sequence[CategorySpend],
    *,
    palette: Palette,
    language: str,
    money: Callable[[int], str],
) -> ft.Control:
    body: list[ft.Control] = [_kicker(t(language, "insights_categories"), palette)]
    if not rows:
        body.append(ft.Text(t(language, "insights_month_empty"), size=TYPE_CAPTION, color=palette.muted))
        return _card(palette, body)
    for item in rows:
        color = palette.paint(item.color) if item.color else palette.muted
        label = f"{item.emoji} {item.name}".strip()
        if item.archived:
            label = f"{label} · {t(language, 'archived')}"
        body.append(
            ft.Column(
                spacing=4,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text(label, size=TYPE_SMALL, color=palette.text, expand=True),
                            ft.Text(
                                f"{money(item.spent_cents)}  {item.percent}%",
                                size=TYPE_SMALL,
                                weight=ft.FontWeight.W_700,
                                color=palette.text,
                            ),
                        ],
                    ),
                    ft.ProgressBar(
                        value=item.percent / 100,
                        color=color,
                        bgcolor=palette.track,
                        bar_height=8,
                    ),
                ],
            )
        )
    return _card(palette, body)


def _split_card(
    snapshot: InsightsSnapshot,
    *,
    palette: Palette,
    language: str,
    money: Callable[[int], str],
) -> ft.Control:
    split = snapshot.split
    body: list[ft.Control] = [
        _kicker(t(language, "insights_split"), palette),
        _split_row(t(language, "insights_night"), split.night_cents, split.night_percent, palette, money, palette.accent),
        _split_row(t(language, "insights_daily"), split.daily_cents, split.daily_percent, palette, money, palette.positive),
    ]
    if snapshot.spent_cents == 0:
        body.append(ft.Text(t(language, "insights_month_empty"), size=TYPE_CAPTION, color=palette.muted))
    return _card(palette, body)


def _split_row(
    label: str,
    cents: int,
    percent: int,
    palette: Palette,
    money: Callable[[int], str],
    color: str,
) -> ft.Control:
    return ft.Column(
        spacing=4,
        controls=[
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text(label, size=TYPE_SMALL, color=palette.text),
                    ft.Text(
                        f"{money(cents)}  {percent}%",
                        size=TYPE_SMALL,
                        weight=ft.FontWeight.W_700,
                        color=palette.text,
                    ),
                ],
            ),
            ft.ProgressBar(value=percent / 100, color=color, bgcolor=palette.track, bar_height=8),
        ],
    )


def _comparison_text(snapshot: InsightsSnapshot, language: str, money: Callable[[int], str]) -> str:
    current = snapshot.spent_cents
    previous = snapshot.previous_cents
    if current == previous:
        return t(language, "vs_last_month_same")
    if current > previous:
        return t(language, "vs_last_month_more", amount=money(current - previous))
    return t(language, "vs_last_month_less", amount=money(previous - current))


def _card(palette: Palette, controls: list[ft.Control]) -> ft.Control:
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=16, vertical=SPACE_MD),
        border_radius=ft.BorderRadius.all(RADIUS_LG),
        bgcolor=palette.surface,
        border=ft.Border.all(1, palette.line),
        content=ft.Column(spacing=SPACE_SM, controls=controls),
    )


def _kicker(text: str, palette: Palette) -> ft.Text:
    return ft.Text(
        text,
        style=ft.TextStyle(
            size=TYPE_SMALL,
            weight=ft.FontWeight.W_600,
            color=palette.muted,
            font_family=FONT_FAMILY,
        ),
    )


def _text_button(label: str, on_click: ClickHandler | None, palette: Palette) -> ft.TextButton:
    return ft.TextButton(
        content=ft.Text(label, size=TYPE_SMALL, weight=ft.FontWeight.W_600, color=palette.link),
        on_click=on_click,
    )


def _back_button(palette: Palette, language: str, on_back: ClickHandler) -> ft.Control:
    return _text_button(t(language, "back"), on_back, palette)
