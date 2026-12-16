"""Budget Animal screens: quick expense entry and history.

A drink at a chip price is one tap (drinks stay selected). Anything else is
category, then amount. The note is optional and never blocks the save.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import flet as ft

from budget_animal.display import day_heading, format_clock, group_by_local_day, rounds_label
from budget_animal.ledger import Ledger, sum_by_category, sum_cents
from budget_animal.models import (
    CATEGORIES,
    CATEGORY_LABELS,
    QUICK_AMOUNT_EUROS,
    Category,
    Expense,
    ExpenseError,
    format_eur,
    parse_amount_to_cents,
)
from budget_animal.paths import default_store_path
from budget_animal.repository import JsonFileExpenseRepository, RepositoryError
from budget_animal.theme import (
    BG,
    CATEGORY_COLOR,
    CATEGORY_HINT,
    CATEGORY_ICON,
    CYAN,
    INK,
    LINE,
    MUTED,
    PINK,
    SURFACE,
    TEXT,
    nightlife_theme,
)

RECENT_LIMIT = 4
CONTENT_MAX_WIDTH = 480


class BudgetAnimalApp:
    def __init__(self, page: ft.Page, store_path: Path | None = None) -> None:
        self.page = page
        self.store_path = store_path or default_store_path()
        self._ledger = Ledger(JsonFileExpenseRepository(self.store_path))
        self.selected = Category.DRINKS
        self._tab = -1
        self._draft_note = ""
        self._draft_amount = ""
        self._nav: ft.NavigationBar | None = None
        self._body: ft.Column | None = None
        self._tiles: dict[Category, ft.Container] = {}
        self._tile_icons: dict[Category, ft.Icon] = {}
        self._tile_labels: dict[Category, ft.Text] = {}
        self._chip_amounts: list[ft.Text] = []
        self._total_text: ft.Text | None = None
        self._rounds_text: ft.Text | None = None
        self._recent_box: ft.Column | None = None
        self._all_rounds: ft.TextButton | None = None
        self._error: ft.Text | None = None
        self._amount_field: ft.TextField | None = None
        self._note_field: ft.TextField | None = None
        self._add_button: ft.Container | None = None

    async def mount(self) -> None:
        self._apply_chrome()
        try:
            await self._ledger.expenses()
        except RepositoryError as exc:
            self._show_storage_error(str(exc))
            return

        self._nav = self._build_nav()
        self.page.navigation_bar = self._nav
        self._body = ft.Column(
            spacing=18,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        await self._show_log()
        self.page.add(self._shell())

    def _apply_chrome(self) -> None:
        page = self.page
        page.title = "Budget Animal"
        page.theme_mode = ft.ThemeMode.DARK
        page.theme = nightlife_theme()
        page.dark_theme = nightlife_theme()
        page.theme_animation_style = ft.AnimationStyle.no_animation()
        page.bgcolor = BG
        page.padding = ft.Padding.all(0)
        page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        # Desktop opens phone-shaped. Web and the phone preview ignore this.
        page.window.width = 420
        page.window.height = 880
        page.window.min_width = 360
        page.window.min_height = 640

    def _shell(self) -> ft.Control:
        assert self._body is not None
        return ft.SafeArea(
            expand=True,
            content=ft.Column(
                expand=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        max_width=CONTENT_MAX_WIDTH,
                        expand=True,
                        padding=ft.Padding.only(left=16, top=14, right=16, bottom=10),
                        content=self._body,
                    )
                ],
            ),
        )

    def _show_storage_error(self, message: str) -> None:
        self.page.add(
            ft.SafeArea(
                content=ft.Container(
                    padding=ft.Padding.all(24),
                    content=ft.Column(
                        spacing=12,
                        controls=[
                            self._wordmark(),
                            ft.Text(
                                "Couldn't open your expenses.",
                                size=20,
                                weight=ft.FontWeight.W_700,
                                color=TEXT,
                            ),
                            ft.Text(message, size=14, color=MUTED, selectable=True),
                            ft.Text("Nothing was changed.", size=14, color=PINK),
                        ],
                    ),
                )
            )
        )

    async def _show_log(self) -> None:
        self._tab = 0
        self._tiles = {}
        self._tile_icons = {}
        self._tile_labels = {}
        self._chip_amounts = []
        expenses = await self._ledger.expenses()
        self._total_text = self._amount_text(format_eur(sum_cents(expenses)))
        self._rounds_text = ft.Text(rounds_label(len(expenses)), size=13, color=MUTED)
        self._error = ft.Text("", size=13, color=PINK, visible=False)
        self._recent_box = ft.Column(spacing=8)
        self._all_rounds = ft.TextButton(
            content=ft.Text("All rounds", size=13, weight=ft.FontWeight.W_600, color=CYAN),
            on_click=self._open_history,
        )
        self._amount_field = self._field(
            "Other amount",
            value=self._draft_amount,
            expand=True,
            keyboard_type=ft.KeyboardType.TEXT,
            text_input_action=ft.TextInputAction.DONE,
            on_change=self._remember_amount,
            on_blur=self._remember_amount,
            on_submit=self._add_custom,
        )
        self._note_field = self._field(
            "Note, optional",
            value=self._draft_note,
            text_input_action=ft.TextInputAction.DONE,
            on_change=self._remember_note,
            on_blur=self._remember_note,
            on_submit=self._add_custom,
        )
        self._add_button = ft.Container(
            width=84,
            height=52,
            border_radius=ft.BorderRadius.all(16),
            bgcolor=CATEGORY_COLOR[self.selected],
            alignment=ft.Alignment.CENTER,
            ink=True,
            on_click=self._add_custom,
            content=ft.Text("Add", size=16, weight=ft.FontWeight.W_700, color=INK),
        )
        assert self._body is not None
        self._body.controls = [
            self._wordmark(),
            self._total_card(self._total_text, self._rounds_text),
            ft.Column(
                spacing=8,
                controls=[
                    self._kicker("What was it"),
                    ft.Row(
                        wrap=True,
                        spacing=8,
                        run_spacing=8,
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=[self._category_tile(category) for category in CATEGORIES],
                    ),
                ],
            ),
            ft.Column(
                spacing=8,
                controls=[
                    self._kicker("How much"),
                    ft.Row(
                        wrap=True,
                        spacing=8,
                        run_spacing=8,
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=[self._amount_chip(euros) for euros in QUICK_AMOUNT_EUROS],
                    ),
                    ft.Row(
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[self._amount_field, self._add_button],
                    ),
                ],
            ),
            self._note_field,
            self._error,
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[self._kicker("Latest"), self._all_rounds],
            ),
            self._recent_box,
        ]
        self._fill_recent(expenses)
        self._paint_selection()

    async def _show_history(self) -> None:
        self._tab = 1
        # Keep the field references so a blur that arrives after this navigation
        # can still store the draft. The next log screen replaces the fields.
        expenses = await self._ledger.expenses()
        assert self._body is not None
        self._body.controls = self._history_controls(expenses)

    def _history_controls(self, expenses: list[Expense]) -> list[ft.Control]:
        controls: list[ft.Control] = [
            self._wordmark(),
            self._total_card(
                self._amount_text(format_eur(sum_cents(expenses))),
                ft.Text(rounds_label(len(expenses)), size=13, color=MUTED),
            ),
        ]
        totals = sum_by_category(expenses)
        pills = [
            self._category_pill(category, totals[category])
            for category in CATEGORIES
            if totals[category] > 0
        ]
        if pills:
            controls.append(
                ft.Row(wrap=True, spacing=8, run_spacing=8, controls=pills)
            )
        if not expenses:
            controls.append(self._empty_history())
        else:
            now = datetime.now().astimezone()
            for day, items in group_by_local_day(expenses, now=now):
                controls.append(self._kicker(day_heading(day, today=now.date())))
                controls.extend(self._expense_row(item) for item in items)
        controls.append(self._store_caption())
        return controls

    async def _on_nav(self, event: ft.Event[ft.NavigationBar]) -> None:
        index = event.control.selected_index
        if index == self._tab:
            return
        self._capture_draft()
        if index == 0:
            await self._show_log()
        else:
            await self._show_history()
        self.page.update()

    async def _open_history(self, _event: ft.Event[ft.TextButton]) -> None:
        self._capture_draft()
        if self._nav is not None:
            self._nav.selected_index = 1
        await self._show_history()
        self.page.update()

    def _bind_category(self, category: Category):
        async def _on_click(_event: ft.Event[ft.Container]) -> None:
            self.selected = category
            self._paint_selection()
            self.page.update()

        return _on_click

    def _bind_amount(self, euros: int):
        async def _on_click(_event: ft.Event[ft.Container]) -> None:
            await self._log_cents(euros * 100)

        return _on_click

    async def _add_custom(self, _event: ft.Event[ft.Control] | None = None) -> None:
        raw = self._amount_field.value if self._amount_field is not None else ""
        try:
            cents = parse_amount_to_cents(raw or "")
        except ExpenseError as exc:
            self._set_error(str(exc))
            self.page.update()
            return
        await self._log_cents(cents)

    async def _log_cents(self, amount_cents: int) -> None:
        note = self._note_field.value if self._note_field is not None else self._draft_note
        try:
            expense = await self._ledger.log(
                category=self.selected,
                amount_cents=amount_cents,
                note=note or "",
            )
        except ExpenseError as exc:
            self._set_error(str(exc))
            self.page.update()
            return
        except RepositoryError:
            self._set_error("")
            self.page.update()
            self._toast("Couldn't save that. Nothing else was changed.")
            return

        self._draft_note = ""
        self._draft_amount = ""
        saved = expense
        # Rebuild the form. Updating a focused TextField's value in place does
        # not clear what the person just typed, so the next tap would reuse it.
        await self._show_log()
        self.page.update()

        async def _undo() -> None:
            try:
                await self._ledger.delete(saved.id)
            except RepositoryError:
                self._toast("Couldn't undo that.")
                return
            await self._refresh_current()
            self.page.update()

        label = CATEGORY_LABELS[expense.category].lower()
        self._toast(f"{format_eur(expense.amount_cents)} {label} logged", undo=_undo)

    async def _delete(self, expense_id: str) -> None:
        try:
            removed = await self._ledger.delete(expense_id)
        except RepositoryError:
            self._toast("Couldn't update the saved list.")
            return
        if removed is None:
            return
        await self._refresh_current()
        self.page.update()

        async def _undo() -> None:
            try:
                await self._ledger.restore(removed)
            except RepositoryError:
                self._toast("Couldn't bring that round back.")
                return
            await self._refresh_current()
            self.page.update()

        label = CATEGORY_LABELS[removed.category].lower()
        self._toast(f"Removed {format_eur(removed.amount_cents)} {label}", undo=_undo)

    async def _refresh_current(self) -> None:
        if self._tab == 0:
            await self._refresh_log_figures()
        else:
            await self._show_history()

    async def _refresh_log_figures(self) -> None:
        self._fill_recent(await self._ledger.expenses())

    def _fill_recent(self, expenses: list[Expense]) -> None:
        if self._total_text is not None:
            self._total_text.value = format_eur(sum_cents(expenses))
        if self._rounds_text is not None:
            self._rounds_text.value = rounds_label(len(expenses))
        if self._recent_box is None or self._all_rounds is None:
            return
        shown = expenses[:RECENT_LIMIT]
        if shown:
            self._recent_box.controls = [self._expense_row(item) for item in shown]
        else:
            self._recent_box.controls = [
                ft.Text("Your rounds will land here.", size=13, color=MUTED)
            ]
        self._all_rounds.visible = len(expenses) > RECENT_LIMIT

    def _remember_note(self, event: ft.Event[ft.TextField]) -> None:
        if event.control is self._note_field:
            self._draft_note = event.control.value or ""

    def _remember_amount(self, event: ft.Event[ft.TextField]) -> None:
        if event.control is self._amount_field:
            self._draft_amount = event.control.value or ""

    def _capture_draft(self) -> None:
        # on_change keeps the draft current. value can still be empty here if
        # the field has not flushed, so only adopt a non-empty value.
        if self._note_field is not None and self._note_field.value:
            self._draft_note = self._note_field.value
        if self._amount_field is not None and self._amount_field.value:
            self._draft_amount = self._amount_field.value

    def _set_error(self, message: str) -> None:
        if self._error is None:
            return
        self._error.value = message
        self._error.visible = bool(message)

    def _paint_selection(self) -> None:
        for category, tile in self._tiles.items():
            selected = category == self.selected
            accent = CATEGORY_COLOR[category]
            tile.bgcolor = ft.Colors.with_opacity(0.16, accent) if selected else SURFACE
            tile.border = ft.Border.all(1.5 if selected else 1, accent if selected else LINE)
            self._tile_icons[category].color = accent if selected else MUTED
            self._tile_labels[category].color = TEXT if selected else MUTED
        accent = CATEGORY_COLOR[self.selected]
        for amount in self._chip_amounts:
            amount.color = accent
        if self._add_button is not None:
            self._add_button.bgcolor = accent

    def _toast(self, message: str, undo=None) -> None:
        async def _on_action(_event: ft.Event[ft.SnackBar]) -> None:
            if undo is not None:
                await undo()

        self.page.pop_dialog()
        self.page.show_dialog(
            ft.SnackBar(
                content=ft.Text(message, color=TEXT),
                bgcolor="#221C2E",
                behavior=ft.SnackBarBehavior.FLOATING,
                margin=ft.Margin.only(left=16, right=16, bottom=96),
                duration=ft.Duration(milliseconds=3200),
                persist=False,
                action="Undo" if undo else None,
                on_action=_on_action if undo else None,
            )
        )

    def _build_nav(self) -> ft.NavigationBar:
        return ft.NavigationBar(
            selected_index=0,
            bgcolor="#100E18",
            indicator_color=ft.Colors.with_opacity(0.28, PINK),
            elevation=0,
            label_behavior=ft.NavigationBarLabelBehavior.ALWAYS_SHOW,
            destinations=[
                ft.NavigationBarDestination(icon=ft.Icons.NIGHTLIFE, label="Log"),
                ft.NavigationBarDestination(icon=ft.Icons.RECEIPT_LONG, label="History"),
            ],
            on_change=self._on_nav,
        )

    def _wordmark(self) -> ft.Control:
        return ft.Column(
            spacing=8,
            controls=[
                ft.Row(
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(
                            width=10,
                            height=10,
                            bgcolor=PINK,
                            border_radius=ft.BorderRadius.all(10),
                            shadow=ft.BoxShadow(
                                blur_radius=12,
                                spread_radius=1,
                                color=ft.Colors.with_opacity(0.9, PINK),
                            ),
                        ),
                        ft.Text(
                            "BUDGET ANIMAL",
                            style=ft.TextStyle(
                                size=18,
                                weight=ft.FontWeight.W_800,
                                letter_spacing=2.4,
                                color=TEXT,
                            ),
                        ),
                    ],
                ),
                ft.Text("Log a round before you forget it.", size=13, color=MUTED),
                ft.Container(
                    height=2,
                    border_radius=ft.BorderRadius.all(2),
                    gradient=ft.LinearGradient(
                        begin=ft.Alignment.CENTER_LEFT,
                        end=ft.Alignment.CENTER_RIGHT,
                        colors=[PINK, CYAN, "#D6FF4A"],
                    ),
                ),
            ],
        )

    def _total_card(self, amount: ft.Text, rounds: ft.Text) -> ft.Control:
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=18, vertical=16),
            border_radius=ft.BorderRadius.all(24),
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=["#241428", "#12141C"],
            ),
            border=ft.Border.all(1, "#3A2A48"),
            shadow=[
                ft.BoxShadow(
                    blur_radius=28,
                    spread_radius=-6,
                    color=ft.Colors.with_opacity(0.5, PINK),
                    offset=ft.Offset(x=0, y=10),
                ),
                ft.BoxShadow(
                    blur_radius=16,
                    spread_radius=-8,
                    color=ft.Colors.with_opacity(0.28, CYAN),
                    offset=ft.Offset(x=0, y=-2),
                ),
            ],
            content=ft.Column(
                spacing=2,
                controls=[
                    self._kicker("Logged"),
                    amount,
                    rounds,
                ],
            ),
        )

    def _amount_text(self, value: str) -> ft.Text:
        return ft.Text(
            value,
            style=ft.TextStyle(
                size=42,
                weight=ft.FontWeight.W_700,
                color=TEXT,
                letter_spacing=-0.6,
            ),
        )

    def _category_tile(self, category: Category) -> ft.Container:
        icon = ft.Icon(icon=CATEGORY_ICON[category], size=22, color=MUTED)
        label = ft.Text(
            CATEGORY_LABELS[category],
            size=12,
            weight=ft.FontWeight.W_600,
            color=MUTED,
        )
        self._tile_icons[category] = icon
        self._tile_labels[category] = label
        tile = ft.Container(
            width=104,
            height=74,
            border_radius=ft.BorderRadius.all(18),
            bgcolor=SURFACE,
            border=ft.Border.all(1, LINE),
            alignment=ft.Alignment.CENTER,
            ink=True,
            tooltip=CATEGORY_HINT[category],
            on_click=self._bind_category(category),
            content=ft.Column(
                spacing=4,
                tight=True,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[icon, label],
            ),
        )
        self._tiles[category] = tile
        return tile

    def _amount_chip(self, euros: int) -> ft.Container:
        amount = ft.Text(
            format_eur(euros * 100),
            size=16,
            weight=ft.FontWeight.W_700,
            color=CATEGORY_COLOR[self.selected],
        )
        self._chip_amounts.append(amount)
        return ft.Container(
            width=100,
            height=48,
            border_radius=ft.BorderRadius.all(16),
            bgcolor=SURFACE,
            border=ft.Border.all(1, LINE),
            alignment=ft.Alignment.CENTER,
            ink=True,
            on_click=self._bind_amount(euros),
            content=amount,
        )

    def _expense_row(self, expense: Expense) -> ft.Container:
        color = CATEGORY_COLOR[expense.category]
        subtitle = format_clock(expense.created_at)
        if expense.note:
            subtitle = f"{subtitle}  ·  {expense.note}"

        async def _remove(_event: ft.Event[ft.IconButton], expense_id: str = expense.id) -> None:
            await self._delete(expense_id)

        remove_label = (
            f"Remove {CATEGORY_LABELS[expense.category]} {format_eur(expense.amount_cents)}"
        )
        return ft.Container(
            border_radius=ft.BorderRadius.all(16),
            bgcolor=SURFACE,
            padding=ft.Padding.symmetric(horizontal=12, vertical=8),
            content=ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
                controls=[
                    ft.Container(
                        width=4,
                        height=36,
                        bgcolor=color,
                        border_radius=ft.BorderRadius.all(4),
                    ),
                    ft.Column(
                        expand=True,
                        spacing=2,
                        controls=[
                            ft.Text(
                                CATEGORY_LABELS[expense.category],
                                size=15,
                                weight=ft.FontWeight.W_600,
                                color=TEXT,
                            ),
                            ft.Text(
                                subtitle,
                                size=12,
                                color=MUTED,
                                max_lines=2,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                        ],
                    ),
                    ft.Text(
                        format_eur(expense.amount_cents),
                        size=16,
                        weight=ft.FontWeight.W_700,
                        color=color,
                    ),
                    ft.Semantics(
                        label=remove_label,
                        button=True,
                        content=ft.IconButton(
                            icon=ft.Icons.CLOSE,
                            icon_size=18,
                            icon_color=MUTED,
                            on_click=_remove,
                        ),
                    ),
                ],
            ),
        )

    def _category_pill(self, category: Category, cents: int) -> ft.Container:
        color = CATEGORY_COLOR[category]
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=10, vertical=6),
            border_radius=ft.BorderRadius.all(20),
            bgcolor=ft.Colors.with_opacity(0.14, color),
            border=ft.Border.all(1, ft.Colors.with_opacity(0.45, color)),
            content=ft.Text(
                f"{CATEGORY_LABELS[category]} {format_eur(cents)}",
                size=12,
                weight=ft.FontWeight.W_600,
                color=TEXT,
            ),
        )

    def _empty_history(self) -> ft.Control:
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=8, vertical=28),
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
                controls=[
                    ft.Icon(icon=ft.Icons.NIGHTLIFE, size=36, color=PINK),
                    ft.Text(
                        "Nothing logged yet",
                        size=18,
                        weight=ft.FontWeight.W_700,
                        color=TEXT,
                    ),
                    ft.Text("The night is young.", size=13, color=MUTED),
                ],
            ),
        )

    def _store_caption(self) -> ft.Text:
        path = self.store_path
        try:
            display = "~/" + path.relative_to(Path.home()).as_posix()
        except ValueError:
            display = str(path)
        return ft.Text(
            f"On this computer · {display}",
            size=11,
            color=MUTED,
            selectable=True,
        )

    def _kicker(self, text: str) -> ft.Text:
        return ft.Text(
            text.upper(),
            style=ft.TextStyle(
                size=11,
                weight=ft.FontWeight.W_700,
                letter_spacing=1.5,
                color=MUTED,
            ),
        )

    def _field(self, hint: str, **extra: object) -> ft.TextField:
        radius = ft.BorderRadius.all(16)
        return ft.TextField(
            hint_text=hint,
            filled=True,
            bgcolor=SURFACE,
            color=TEXT,
            cursor_color=CYAN,
            border={
                ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                    border_radius=radius,
                    side=ft.BorderSide(width=1, color=LINE),
                ),
                ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                    border_radius=radius,
                    side=ft.BorderSide(width=1.5, color=PINK),
                ),
            },
            hint_style=ft.TextStyle(color=MUTED, size=15),
            text_style=ft.TextStyle(color=TEXT, size=16, weight=ft.FontWeight.W_600),
            content_padding=ft.Padding.symmetric(horizontal=14, vertical=12),
            **extra,  # type: ignore[arg-type]
        )


async def main(page: ft.Page) -> None:
    await BudgetAnimalApp(page).mount()
