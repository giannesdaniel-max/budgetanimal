"""Budget Animal screens.

Home is this month plus quick entry. Plans holds the limits. Categories is
where those tiles are edited. History groups rounds by night. Settings keeps
the hour a night ends.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import flet as ft

from budget_animal.display import (
    format_clock,
    group_by_night,
    logged_on_this_night,
    month_label,
    night_heading,
    night_possessive,
    rounds_label,
)
from budget_animal.ledger import HomeSnapshot, Ledger, LimitWarning, LogResult, Progress
from budget_animal.limits import LimitCrossing, LimitLevel, bar_fraction
from budget_animal.models import (
    QUICK_AMOUNT_EUROS,
    Expense,
    ExpenseError,
    Settings,
    SpendingCategory,
    format_clock_of_day,
    format_eur,
    night_date_for,
    parse_amount_to_cents,
    parse_clock,
    parse_iso_date,
    parse_limit_to_cents,
)
from budget_animal.paths import default_store_path
from budget_animal.repository import JsonFileBudgetRepository, RepositoryError
from budget_animal.theme import (
    BG,
    COLOR_SWATCHES,
    INK,
    LEVEL_COLOR,
    LINE,
    MINT,
    MUTED,
    OVER,
    SURFACE,
    TEXT,
    nightlife_theme,
)

RECENT_LIMIT = 4
CONTENT_MAX_WIDTH = 480
NIGHT_END_PRESETS = ("04:00", "05:00", "06:00", "07:00")


class BudgetAnimalApp:
    def __init__(self, page: ft.Page, store_path: Path | None = None) -> None:
        self.page = page
        self.store_path = store_path or default_store_path()
        self._ledger = Ledger(JsonFileBudgetRepository(self.store_path))
        self.selected_id = "drinks"
        self._entry_night: date | None = None
        self._tab = -1
        self._screen = "home"
        self._draft_note = ""
        self._draft_amount = ""
        self._plan_open = False
        self._plan_draft = ""
        self._night_open = False
        self._night_draft = ""
        self._limit_night_draft = ""
        self._limit_month_draft = ""
        self._form_color = COLOR_SWATCHES[0]
        self._form_return_tab = 2
        self._editing: Expense | None = None
        self._edit_night: date | None = None
        self._edit_category_id = "drinks"
        self._category_id_for_form: str | None = None
        self._nav: ft.NavigationBar | None = None
        self._body: ft.Column | None = None
        self._amount_field: ft.TextField | None = None
        self._note_field: ft.TextField | None = None
        self._plan_field: ft.TextField | None = None
        self._night_field: ft.TextField | None = None
        self._error: ft.Text | None = None
        self._categories: dict[str, SpendingCategory] = {}

    async def mount(self) -> None:
        self._apply_chrome()
        try:
            await self._ledger.categories()
        except RepositoryError as exc:
            self._show_storage_error(str(exc))
            return

        self._nav = self._build_nav()
        self.page.navigation_bar = self._nav
        self._body = ft.Column(
            spacing=16,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        await self._show_home()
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
                        padding=ft.Padding.only(left=16, top=12, right=16, bottom=8),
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
                            ft.Text("Nothing was changed.", size=14, color=OVER),
                        ],
                    ),
                )
            )
        )

    async def _remember_categories(self) -> list[SpendingCategory]:
        categories = await self._ledger.categories()
        self._categories = {category.id: category for category in categories}
        return categories

    async def _show_home(self) -> None:
        self._tab = 0
        self._screen = "home"
        home = await self._ledger.home()
        categories = await self._remember_categories()
        active = [category for category in categories if not category.archived]
        if active and self.selected_id not in {category.id for category in active}:
            self.selected_id = active[0].id
        selected = next((category for category in active if category.id == self.selected_id), None)
        accent = selected.color if selected is not None else MINT
        expenses = await self._ledger.expenses()
        self._error = ft.Text("", size=13, color=OVER, visible=False)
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
        add_button = ft.Container(
            width=84,
            height=52,
            border_radius=ft.BorderRadius.all(16),
            bgcolor=accent,
            alignment=ft.Alignment.CENTER,
            ink=True,
            on_click=self._add_custom,
            content=ft.Text("Add", size=16, weight=ft.FontWeight.W_700, color=INK),
        )
        tiles = [self._category_tile(category) for category in active]
        tiles.append(self._new_category_tile())
        controls: list[ft.Control] = [
            self._wordmark(),
            self._month_card(home, expenses, categories),
            self._kicker("Log a round"),
            ft.Row(
                wrap=True,
                spacing=8,
                run_spacing=8,
                alignment=ft.MainAxisAlignment.CENTER,
                controls=tiles,
            ),
        ]
        if not active:
            controls.append(ft.Text("Add a category, then tap it to log a round.", size=14, color=MUTED))
        else:
            controls.extend(
                [
                    ft.Row(
                        wrap=True,
                        spacing=8,
                        run_spacing=8,
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=[self._amount_chip(euros, accent) for euros in QUICK_AMOUNT_EUROS],
                    ),
                    ft.Row(
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[self._amount_field, add_button],
                    ),
                    self._note_field,
                    self._night_row(home),
                    self._error,
                ]
            )
        assert self._body is not None
        self._body.controls = controls

    async def _show_history(self) -> None:
        self._tab = 3
        self._screen = "history"
        self._amount_field = None
        self._note_field = None
        await self._remember_categories()
        expenses = await self._ledger.expenses()
        settings = await self._ledger.settings()
        home = await self._ledger.home()
        controls: list[ft.Control] = [
            self._wordmark(),
            ft.Text(rounds_label(len(expenses)), size=13, color=MUTED),
        ]
        if not expenses:
            controls.append(self._empty_history())
        else:
            for night, items in group_by_night(expenses):
                spent = sum(item.amount_cents for item in items)
                controls.append(
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            self._kicker(night_heading(night, tonight=home.tonight)),
                            ft.Text(format_eur(spent), size=13, weight=ft.FontWeight.W_700, color=TEXT),
                        ],
                    )
                )
                controls.extend(
                    self._expense_row(item, editable=True, night_end=settings.night_end)
                    for item in items
                )
        assert self._body is not None
        self._body.controls = controls

    async def _show_plans(self) -> None:
        self._tab = 1
        self._screen = "plans"
        self._amount_field = None
        self._note_field = None
        home = await self._ledger.home()
        settings = await self._ledger.settings()
        assert self._body is not None
        self._body.controls = [
            self._wordmark(),
            self._progress_line("Tonight", home.night),
            ft.Text(
                "Tonight's plan replaces the night limit for this night only.",
                size=13,
                color=MUTED,
            ),
            self._plan_row(home),
            self._kicker("Defaults"),
            ft.Text("Leave a field empty to turn that limit off.", size=13, color=MUTED),
            self._field(
                "Night limit",
                value=self._seed_limit_draft("night", settings.night_limit_cents),
                key="night-limit",
                on_change=self._remember_night_limit,
                on_blur=self._remember_night_limit,
            ),
            self._field(
                "Month limit",
                value=self._seed_limit_draft("month", settings.month_limit_cents),
                key="month-limit",
                on_change=self._remember_month_limit,
                on_blur=self._remember_month_limit,
            ),
            self._text_button("Save limits", self._save_limits),
        ]

    async def _show_categories(self) -> None:
        self._tab = 2
        self._screen = "categories"
        self._amount_field = None
        self._note_field = None
        categories = await self._remember_categories()
        active = [category for category in categories if not category.archived]
        archived = [category for category in categories if category.archived]
        controls: list[ft.Control] = [self._wordmark(), self._kicker("Categories")]
        if not active:
            controls.append(ft.Text("No categories yet.", size=13, color=MUTED))
        for index, category in enumerate(active):
            controls.append(self._category_admin_row(category, index, len(active)))
        controls.append(self._text_button("Add category", self._open_new_category))
        if archived:
            controls.append(self._kicker("Archived"))
            controls.append(
                ft.Text("Hidden from entry. History still shows them.", size=13, color=MUTED)
            )
            for category in archived:
                controls.append(self._archived_row(category))
        assert self._body is not None
        self._body.controls = controls

    async def _show_settings(self) -> None:
        self._tab = 4
        self._screen = "settings"
        self._amount_field = None
        self._note_field = None
        settings = await self._ledger.settings()
        controls: list[ft.Control] = [
            self._wordmark(),
            self._kicker("Night ends"),
            ft.Text(
                "A round before this time counts toward the previous evening. "
                "Rounds already logged keep the night you gave them.",
                size=13,
                color=MUTED,
            ),
            ft.Row(
                wrap=True,
                spacing=8,
                run_spacing=8,
                controls=[
                    self._choice_chip(
                        label,
                        selected=format_clock_of_day(settings.night_end) == label,
                        on_click=self._bind_night_end(label),
                    )
                    for label in NIGHT_END_PRESETS
                ],
            ),
            self._kicker("On this computer"),
            self._store_caption(),
        ]
        assert self._body is not None
        self._body.controls = controls

    async def _show_editor(self, expense: Expense) -> None:
        self._screen = "edit"
        self._editing = expense
        self._edit_night = expense.night_date
        self._edit_category_id = expense.category_id
        categories = await self._remember_categories()
        home = await self._ledger.home()
        choices = [category for category in categories if not category.archived]
        current = self._categories.get(expense.category_id)
        if current is not None and current.archived:
            choices = [current, *choices]
        self._edit_amount = self._field("Amount", value=_amount_text(expense.amount_cents))
        self._edit_note = self._field("Note, optional", value=expense.note)
        self._edit_date = self._field("Night, 2026-12-13", value=expense.night_date.isoformat())
        assert self._body is not None
        self._body.controls = [
            self._kicker("Edit round"),
            ft.Text(
                night_heading(expense.night_date, tonight=home.tonight),
                size=16,
                weight=ft.FontWeight.W_700,
                color=TEXT,
            ),
            ft.Row(
                wrap=True,
                spacing=8,
                run_spacing=8,
                controls=[self._edit_category_chip(category) for category in choices],
            ),
            self._edit_amount,
            self._edit_note,
            self._edit_date,
            ft.Text("The date is the evening it counts toward.", size=12, color=MUTED),
            ft.Row(
                spacing=8,
                controls=[
                    self._text_button("Back", self._back_from_editor),
                    self._text_button("Save", self._save_edit),
                ],
            ),
        ]

    async def _show_category_form(self, category: SpendingCategory | None) -> None:
        self._screen = "category"
        if category is None:
            self._category_id_for_form = None
        else:
            self._category_id_for_form = category.id
            self._form_color = category.color
        self._form_name = self._field("Name", value="" if category is None else category.name)
        self._form_emoji = self._field("Emoji", value="" if category is None else category.emoji)
        assert self._body is not None
        self._body.controls = [
            self._kicker("New category" if category is None else "Edit category"),
            self._form_name,
            self._form_emoji,
            self._kicker("Color"),
            ft.Row(
                wrap=True,
                spacing=8,
                run_spacing=8,
                controls=[self._swatch(color) for color in COLOR_SWATCHES],
            ),
            ft.Row(
                spacing=8,
                controls=[
                    self._text_button("Back", self._back_from_category),
                    self._text_button("Save", self._save_category_form),
                ],
            ),
        ]

    async def _on_nav(self, event: ft.Event[ft.NavigationBar]) -> None:
        index = event.control.selected_index
        if index == self._tab and self._screen in {
            "home",
            "plans",
            "categories",
            "history",
            "settings",
        }:
            return
        self._capture_draft()
        await self._open_tab(index)
        self.page.update()

    async def _open_tab(self, index: int) -> None:
        if self._nav is not None:
            self._nav.selected_index = index
        if index == 0:
            await self._show_home()
        elif index == 1:
            await self._show_plans()
        elif index == 2:
            await self._show_categories()
        elif index == 3:
            await self._show_history()
        else:
            await self._show_settings()

    def _bind_category(self, category_id: str):
        async def _on_click(_event: ft.Event[ft.Container]) -> None:
            self._capture_draft()
            self.selected_id = category_id
            await self._show_home()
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
            night = await self._chosen_night()
            result = await self._ledger.log(
                category_id=self.selected_id,
                amount_cents=amount_cents,
                note=note or "",
                night_date=night,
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
        saved = result.expense
        await self._show_home()
        self.page.update()
        self._toast(self._logged_message(result), undo=self._undo_add(saved))

    def _undo_add(self, expense: Expense):
        async def _undo() -> None:
            try:
                await self._ledger.delete(expense.id)
            except RepositoryError:
                self._toast("Couldn't undo that.")
                return
            await self._refresh_current()
            self.page.update()

        return _undo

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
        category = self._categories.get(removed.category_id)
        name = category.name.lower() if category is not None else "round"

        async def _undo() -> None:
            try:
                await self._ledger.restore(removed)
            except RepositoryError:
                self._toast("Couldn't bring that round back.")
                return
            await self._refresh_current()
            self.page.update()

        self._toast(f"Removed {format_eur(removed.amount_cents)} {name}", undo=_undo)

    async def _refresh_current(self) -> None:
        if self._screen == "edit" and self._editing is not None:
            fresh = next(
                (item for item in await self._ledger.expenses() if item.id == self._editing.id),
                None,
            )
            if fresh is None:
                await self._show_history()
            else:
                await self._show_editor(fresh)
        else:
            await self._open_tab(self._tab if self._tab >= 0 else 0)

    async def _chosen_night(self) -> date | None:
        if self._night_open and self._night_field is not None and (self._night_field.value or "").strip():
            return parse_iso_date(self._night_field.value or "")
        return self._entry_night

    async def _toggle_plan(self, _event: ft.Event[ft.TextButton]) -> None:
        self._capture_draft()
        self._plan_open = not self._plan_open
        if self._plan_open:
            home = await self._ledger.home()
            self._plan_draft = (
                "" if home.night.limit_cents is None else _amount_text(home.night.limit_cents)
            )
        await self._show_plans()
        self.page.update()

    async def _save_plan(self, _event: ft.Event[ft.TextButton]) -> None:
        raw = self._plan_field.value if self._plan_field is not None else ""
        try:
            home = await self._ledger.home()
            await self._ledger.set_night_plan(home.tonight, raw or "")
        except ExpenseError as exc:
            self._set_error(str(exc))
            self.page.update()
            return
        except RepositoryError:
            self._toast("Couldn't save tonight's plan.")
            return
        self._plan_open = False
        await self._show_plans()
        self.page.update()

    async def _clear_plan(self, _event: ft.Event[ft.TextButton]) -> None:
        try:
            home = await self._ledger.home()
            await self._ledger.set_night_plan(home.tonight, "")
        except RepositoryError:
            self._toast("Couldn't clear tonight's plan.")
            return
        self._plan_open = False
        await self._show_plans()
        self.page.update()

    def _set_entry_night(self, night: date | None):
        async def _on_click(_event: ft.Event[ft.TextButton]) -> None:
            self._capture_draft()
            self._entry_night = night
            self._night_draft = ""
            await self._show_home()
            self.page.update()

        return _on_click

    async def _toggle_night(self, _event: ft.Event[ft.TextButton]) -> None:
        self._capture_draft()
        self._night_open = not self._night_open
        await self._show_home()
        self.page.update()

    async def _apply_night_text(self, _event: ft.Event[ft.Control]) -> None:
        raw = self._night_field.value if self._night_field is not None else ""
        try:
            chosen = parse_iso_date(raw or "")
            home = await self._ledger.home()
            if chosen > home.tonight:
                raise ExpenseError("That night hasn't started.")
        except ExpenseError as exc:
            self._set_error(str(exc))
            self.page.update()
            return
        self._capture_draft()
        self._entry_night = chosen
        self._night_open = False
        await self._show_home()
        self.page.update()

    def _bind_night_end(self, label: str):
        async def _on_click(_event: ft.Event[ft.Container]) -> None:
            await self._save_night_end(label)

        return _on_click

    async def _save_night_end(self, label: str) -> None:
        try:
            current = await self._ledger.settings()
            await self._ledger.save_settings(
                Settings(
                    night_limit_cents=current.night_limit_cents,
                    month_limit_cents=current.month_limit_cents,
                    night_end=parse_clock(label),
                )
            )
        except (ExpenseError, RepositoryError) as exc:
            self._toast(str(exc) if isinstance(exc, ExpenseError) else "Couldn't save that.")
            return
        await self._show_settings()
        self.page.update()

    def _seed_limit_draft(self, which: str, cents: int | None) -> str:
        text = "" if cents is None else _amount_text(cents)
        if which == "night":
            self._limit_night_draft = text
        else:
            self._limit_month_draft = text
        return text

    def _remember_night_limit(self, event: ft.Event[ft.TextField]) -> None:
        self._limit_night_draft = event.control.value or ""

    def _remember_month_limit(self, event: ft.Event[ft.TextField]) -> None:
        self._limit_month_draft = event.control.value or ""

    async def _save_limits(self, _event: ft.Event[ft.TextButton]) -> None:
        night_field = self._find_field("night-limit")
        month_field = self._find_field("month-limit")
        night_raw = night_field.value or self._limit_night_draft
        month_raw = month_field.value or self._limit_month_draft
        try:
            night_limit = parse_limit_to_cents(night_raw)
            month_limit = parse_limit_to_cents(month_raw)
            current = await self._ledger.settings()
            await self._ledger.save_settings(
                Settings(
                    night_limit_cents=night_limit,
                    month_limit_cents=month_limit,
                    night_end=current.night_end,
                )
            )
        except ExpenseError as exc:
            self._toast(str(exc))
            return
        except RepositoryError:
            self._toast("Couldn't save the limits.")
            return
        await self._show_plans()
        self.page.update()
        self._toast("Limits saved.")

    def _find_field(self, key: str) -> ft.TextField:
        assert self._body is not None
        for control in self._walk(self._body):
            if isinstance(control, ft.TextField) and control.key == key:
                return control
        raise ExpenseError("That field is missing.")

    def _walk(self, control: ft.Control):
        yield control
        children = getattr(control, "controls", None)
        content = getattr(control, "content", None)
        if children:
            for child in children:
                yield from self._walk(child)
        elif content is not None and isinstance(content, ft.Control):
            yield from self._walk(content)

    async def _open_edit(self, expense_id: str) -> None:
        expense = next((item for item in await self._ledger.expenses() if item.id == expense_id), None)
        if expense is None:
            return
        await self._show_editor(expense)
        self.page.update()

    async def _back_from_editor(self, _event: ft.Event[ft.TextButton]) -> None:
        await self._show_history()
        self.page.update()

    async def _save_edit(self, _event: ft.Event[ft.TextButton]) -> None:
        if self._editing is None:
            return
        try:
            night = parse_iso_date(self._edit_date.value or "")
            result = await self._ledger.update(
                self._editing.id,
                category_id=self._edit_category_id,
                amount_cents=parse_amount_to_cents(self._edit_amount.value or ""),
                note=self._edit_note.value or "",
                night_date=night,
            )
        except ExpenseError as exc:
            self._toast(str(exc))
            return
        except RepositoryError:
            self._toast("Couldn't save that round.")
            return
        await self._show_history()
        self.page.update()
        self._toast(self._logged_message(result, verb="updated"))

    def _pick_edit_category(self, category_id: str):
        async def _on_click(_event: ft.Event[ft.Container]) -> None:
            if self._editing is None:
                return
            try:
                typed = parse_amount_to_cents(self._edit_amount.value or "")
            except ExpenseError:
                typed = self._editing.amount_cents
            try:
                night = parse_iso_date(self._edit_date.value or "")
            except ExpenseError:
                night = self._editing.night_date
            self._editing = Expense(
                id=self._editing.id,
                amount_cents=typed,
                category_id=category_id,
                note=self._edit_note.value or "",
                created_at=self._editing.created_at,
                night_date=night,
            )
            await self._show_editor(self._editing)
            self.page.update()

        return _on_click

    async def _open_new_category(self, _event: ft.Event[ft.Control]) -> None:
        self._form_return_tab = 2
        self._form_color = COLOR_SWATCHES[0]
        await self._show_category_form(None)
        self.page.update()

    async def _open_new_from_home(self, _event: ft.Event[ft.Container]) -> None:
        self._capture_draft()
        self._form_return_tab = 0
        self._form_color = COLOR_SWATCHES[0]
        await self._show_category_form(None)
        self.page.update()

    def _open_category(self, category: SpendingCategory):
        async def _on_click(_event: ft.Event[ft.IconButton]) -> None:
            self._form_return_tab = 2
            await self._show_category_form(category)
            self.page.update()

        return _on_click

    async def _back_from_category(self, _event: ft.Event[ft.TextButton]) -> None:
        await self._open_tab(self._form_return_tab)
        self.page.update()

    async def _save_category_form(self, _event: ft.Event[ft.TextButton]) -> None:
        name = self._form_name.value or ""
        emoji = self._form_emoji.value or ""
        try:
            if self._category_id_for_form is None:
                await self._ledger.add_category(name=name, emoji=emoji, color=self._form_color)
            else:
                await self._ledger.update_category(
                    self._category_id_for_form,
                    name=name,
                    emoji=emoji,
                    color=self._form_color,
                )
        except ExpenseError as exc:
            self._toast(str(exc))
            return
        except RepositoryError:
            self._toast("Couldn't save that category.")
            return
        await self._open_tab(self._form_return_tab)
        self.page.update()

    def _pick_color(self, color: str):
        async def _on_click(_event: ft.Event[ft.Container]) -> None:
            self._form_color = color
            category = self._categories.get(self._category_id_for_form or "")
            draft = None if self._category_id_for_form is None else category
            if draft is not None:
                draft = SpendingCategory(
                    id=draft.id,
                    name=self._form_name.value or draft.name,
                    emoji=self._form_emoji.value or draft.emoji,
                    color=color,
                    position=draft.position,
                    archived=draft.archived,
                )
            elif (self._form_name.value or "") or (self._form_emoji.value or ""):
                draft = SpendingCategory(
                    id="draft",
                    name=self._form_name.value or "",
                    emoji=self._form_emoji.value or "",
                    color=color,
                    position=0,
                )
            await self._show_category_form(draft if self._category_id_for_form else None)
            if self._category_id_for_form is None and draft is not None:
                self._form_name.value = draft.name
                self._form_emoji.value = draft.emoji
            self.page.update()

        return _on_click

    def _move_category(self, category_id: str, direction: int):
        async def _on_click(_event: ft.Event[ft.IconButton]) -> None:
            try:
                await self._ledger.move_category(category_id, direction)
            except ExpenseError as exc:
                self._toast(str(exc))
                return
            await self._show_categories()
            self.page.update()

        return _on_click

    def _remove_category(self, category_id: str):
        async def _on_click(_event: ft.Event[ft.IconButton]) -> None:
            try:
                result = await self._ledger.remove_category(category_id)
            except ExpenseError as exc:
                self._toast(str(exc))
                return
            await self._show_categories()
            self.page.update()
            if result == "archived":
                self._toast("Archived. Older rounds still show it.")
            else:
                self._toast("Removed.")

        return _on_click

    def _restore_category(self, category_id: str):
        async def _on_click(_event: ft.Event[ft.TextButton]) -> None:
            try:
                await self._ledger.restore_category(category_id)
            except ExpenseError as exc:
                self._toast(str(exc))
                return
            await self._show_categories()
            self.page.update()

        return _on_click

    def _logged_message(self, result: LogResult, verb: str = "logged") -> str:
        category = self._categories.get(result.expense.category_id)
        name = category.name.lower() if category is not None else "round"
        message = f"{format_eur(result.expense.amount_cents)} {name} {verb}"
        if result.warnings:
            tonight = self._current_tonight_fallback(result)
            extra = " · ".join(self._warning_line(warning, tonight) for warning in result.warnings)
            message = f"{message} · {extra}"
        return message

    def _current_tonight_fallback(self, result: LogResult) -> date:
        for warning in result.warnings:
            if warning.night is not None and warning.scope == "night":
                return warning.night
        return result.expense.night_date

    def _warning_line(self, warning: LimitWarning, tonight: date) -> str:
        kind = "Over" if warning.crossing == LimitCrossing.OVER else "Near"
        if warning.scope == "night" and warning.night is not None:
            label = night_possessive(warning.night, tonight=tonight)
        elif warning.year is not None and warning.month is not None:
            label = f"the {month_label(warning.year, warning.month)}"
        else:
            label = "the"
        return (
            f"{kind} {label} limit "
            f"({format_eur(warning.spent_cents)} / {format_eur(warning.limit_cents)})"
        )

    def _progress_line(self, title: str, progress: Progress) -> ft.Control:
        color = LEVEL_COLOR[progress.level]
        if progress.limit_cents is None:
            amount = format_eur(progress.spent_cents)
            detail = "No limit"
        else:
            amount = f"{format_eur(progress.spent_cents)} / {format_eur(progress.limit_cents)}"
            detail = {LimitLevel.OK: "On track", LimitLevel.NEAR: "Near the limit", LimitLevel.OVER: "Over the limit"}[
                progress.level
            ]
        controls: list[ft.Control] = [
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    self._kicker(title),
                    ft.Text(amount, size=14, weight=ft.FontWeight.W_700, color=color),
                ],
            )
        ]
        fraction = bar_fraction(progress.spent_cents, progress.limit_cents)
        if fraction is None:
            controls.append(ft.Text(detail, size=12, color=MUTED))
        else:
            controls.append(
                ft.ProgressBar(value=fraction, color=color, bgcolor="#2A2636", bar_height=8)
            )
            controls.append(ft.Text(detail, size=12, color=color))
        return ft.Column(spacing=4, controls=controls)

    def _plan_row(self, home: HomeSnapshot) -> ft.Control:
        if home.using_plan and home.night.limit_cents is not None:
            label = f"Tonight's plan {format_eur(home.night.limit_cents)}"
        elif home.night.limit_cents is not None:
            label = f"Night limit {format_eur(home.night.limit_cents)}"
        else:
            label = "No night limit yet"
        controls: list[ft.Control] = [
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(label, size=14, color=TEXT),
                    self._text_button("Change" if home.night.limit_cents is not None else "Set", self._toggle_plan),
                ],
            )
        ]
        if self._plan_open:
            self._plan_field = self._field("Tonight only", value=self._plan_draft)
            controls.append(self._plan_field)
            controls.append(
                ft.Row(
                    spacing=8,
                    controls=[
                        self._text_button("Save plan", self._save_plan),
                        self._text_button("Use default", self._clear_plan),
                    ],
                )
            )
        return ft.Column(spacing=8, controls=controls)

    def _night_row(self, home: HomeSnapshot) -> ft.Control:
        target = self._entry_night or home.tonight
        controls: list[ft.Control] = [
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(
                        f"Counts for {night_heading(target, tonight=home.tonight)}",
                        size=14,
                        color=TEXT,
                    ),
                    self._text_button("Change", self._toggle_night),
                ],
            )
        ]
        if self._night_open:
            last_night = home.tonight - timedelta(days=1)
            self._night_field = self._field("2026-12-13", value=self._night_draft, on_submit=self._apply_night_text)
            controls.append(
                ft.Row(
                    spacing=8,
                    wrap=True,
                    controls=[
                        self._text_button("Tonight", self._set_entry_night(None)),
                        self._text_button("Last night", self._set_entry_night(last_night)),
                    ],
                )
            )
            controls.append(
                ft.Row(
                    spacing=8,
                    controls=[self._night_field, self._text_button("Use date", self._apply_night_text)],
                )
            )
        return ft.Column(spacing=8, controls=controls)

    def _month_card(
        self,
        home: HomeSnapshot,
        expenses: list[Expense],
        categories: list[SpendingCategory],
    ) -> ft.Control:
        progress = home.month_progress
        color = LEVEL_COLOR[progress.level]
        if progress.limit_cents is None:
            detail = "No month limit"
        else:
            detail = {
                LimitLevel.OK: "On track",
                LimitLevel.NEAR: "Near the limit",
                LimitLevel.OVER: "Over the limit",
            }[progress.level]
        totals: dict[str, int] = {}
        for expense in expenses:
            if expense.night_date.year == home.month_year and expense.night_date.month == home.month:
                totals[expense.category_id] = totals.get(expense.category_id, 0) + expense.amount_cents
        rows: list[ft.Control] = []
        for category in categories:
            cents = totals.get(category.id, 0)
            if cents <= 0:
                continue
            rows.append(
                ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(category.emoji, size=16),
                        ft.Text(category.name, expand=True, size=14, color=TEXT),
                        ft.Text(
                            format_eur(cents),
                            size=14,
                            weight=ft.FontWeight.W_700,
                            color=category.color,
                        ),
                    ],
                )
            )
        if not rows:
            rows.append(ft.Text("Nothing logged this month yet.", size=13, color=MUTED))
        body: list[ft.Control] = [
            self._kicker(month_label(home.month_year, home.month)),
            ft.Text(
                format_eur(progress.spent_cents),
                style=ft.TextStyle(size=40, weight=ft.FontWeight.W_700, color=color),
            ),
        ]
        fraction = bar_fraction(progress.spent_cents, progress.limit_cents)
        if fraction is None:
            body.append(ft.Text(detail, size=12, color=MUTED))
        else:
            body.append(
                ft.Text(
                    f"{format_eur(progress.spent_cents)} / {format_eur(progress.limit_cents)}",
                    size=13,
                    color=color,
                )
            )
            body.append(ft.ProgressBar(value=fraction, color=color, bgcolor="#2A2636", bar_height=8))
            body.append(ft.Text(detail, size=12, color=color))
        body.append(ft.Container(height=4))
        body.extend(rows)
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=16, vertical=14),
            border_radius=ft.BorderRadius.all(24),
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=["#14241C", "#10141C"],
            ),
            border=ft.Border.all(1, "#2A4A3A"),
            content=ft.Column(spacing=6, controls=body),
        )

    def _new_category_tile(self) -> ft.Container:
        return ft.Container(
            width=104,
            height=74,
            border_radius=ft.BorderRadius.all(18),
            bgcolor=SURFACE,
            border=ft.Border.all(1, MINT),
            alignment=ft.Alignment.CENTER,
            ink=True,
            tooltip="New category",
            on_click=self._open_new_from_home,
            content=ft.Column(
                spacing=0,
                tight=True,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text("+", size=26, weight=ft.FontWeight.W_600, color=MINT),
                    ft.Text("New", size=12, weight=ft.FontWeight.W_600, color=MINT),
                ],
            ),
        )

    def _category_tile(self, category: SpendingCategory) -> ft.Container:
        selected = category.id == self.selected_id
        accent = category.color
        return ft.Container(
            width=104,
            height=74,
            border_radius=ft.BorderRadius.all(18),
            bgcolor=ft.Colors.with_opacity(0.16, accent) if selected else SURFACE,
            border=ft.Border.all(1.5 if selected else 1, accent if selected else LINE),
            alignment=ft.Alignment.CENTER,
            ink=True,
            tooltip=category.name,
            on_click=self._bind_category(category.id),
            content=ft.Column(
                spacing=2,
                tight=True,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(category.emoji, size=22),
                    ft.Text(
                        category.name,
                        size=12,
                        weight=ft.FontWeight.W_600,
                        color=TEXT if selected else MUTED,
                    ),
                ],
            ),
        )

    def _amount_chip(self, euros: int, accent: str) -> ft.Container:
        return ft.Container(
            width=100,
            height=48,
            border_radius=ft.BorderRadius.all(16),
            bgcolor=SURFACE,
            border=ft.Border.all(1, LINE),
            alignment=ft.Alignment.CENTER,
            ink=True,
            on_click=self._bind_amount(euros),
            content=ft.Text(
                format_eur(euros * 100),
                size=16,
                weight=ft.FontWeight.W_700,
                color=accent,
            ),
        )

    def _expense_row(
        self,
        expense: Expense,
        *,
        editable: bool,
        night_end=None,
    ) -> ft.Container:
        category = self._categories.get(expense.category_id)
        color = category.color if category is not None else MUTED
        name = category.name if category is not None else "Round"
        emoji = category.emoji if category is not None else "•"
        settings_end = night_end
        if settings_end is None:
            clock = format_clock(expense.created_at)
            subtitle = clock
        else:
            zone = datetime.now().astimezone().tzinfo or timezone.utc
            if logged_on_this_night(expense, night_end=settings_end, tz=zone):
                subtitle = format_clock(expense.created_at, tz=zone)
            else:
                subtitle = "added later"
        if expense.note:
            subtitle = f"{subtitle}  ·  {expense.note}"

        async def _remove(_event: ft.Event[ft.IconButton], expense_id: str = expense.id) -> None:
            await self._delete(expense_id)

        async def _open(_event: ft.Event[ft.Container], expense_id: str = expense.id) -> None:
            if editable:
                await self._open_edit(expense_id)

        return ft.Container(
            border_radius=ft.BorderRadius.all(16),
            bgcolor=SURFACE,
            padding=ft.Padding.symmetric(horizontal=12, vertical=8),
            content=ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
                controls=[
                    ft.Text(emoji, size=20),
                    ft.Container(
                        expand=True,
                        ink=editable,
                        on_click=_open if editable else None,
                        content=ft.Column(
                            spacing=2,
                            controls=[
                                ft.Text(name, size=15, weight=ft.FontWeight.W_600, color=TEXT),
                                ft.Text(
                                    subtitle,
                                    size=12,
                                    color=MUTED,
                                    max_lines=2,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                            ],
                        ),
                    ),
                    ft.Text(format_eur(expense.amount_cents), size=16, weight=ft.FontWeight.W_700, color=color),
                    ft.IconButton(
                        icon=ft.Icons.CLOSE,
                        icon_size=18,
                        icon_color=MUTED,
                        tooltip=f"Remove {name}",
                        on_click=_remove,
                    ),
                ],
            ),
        )

    def _category_admin_row(self, category: SpendingCategory, index: int, count: int) -> ft.Control:
        return ft.Container(
            bgcolor=SURFACE,
            border_radius=ft.BorderRadius.all(16),
            padding=ft.Padding.symmetric(horizontal=10, vertical=4),
            content=ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(category.emoji, size=20),
                    ft.Text(category.name, expand=True, color=TEXT, weight=ft.FontWeight.W_600),
                    ft.IconButton(
                        icon=ft.Icons.KEYBOARD_ARROW_UP,
                        icon_color=MUTED if index == 0 else TEXT,
                        on_click=self._move_category(category.id, -1),
                        tooltip="Move up",
                    ),
                    ft.IconButton(
                        icon=ft.Icons.KEYBOARD_ARROW_DOWN,
                        icon_color=MUTED if index == count - 1 else TEXT,
                        on_click=self._move_category(category.id, 1),
                        tooltip="Move down",
                    ),
                    ft.IconButton(
                        icon=ft.Icons.EDIT,
                        icon_color=MINT,
                        on_click=self._open_category(category),
                        tooltip="Edit",
                    ),
                    ft.IconButton(
                        icon=ft.Icons.DELETE_OUTLINE,
                        icon_color=OVER,
                        on_click=self._remove_category(category.id),
                        tooltip="Delete",
                    ),
                ],
            ),
        )

    def _archived_row(self, category: SpendingCategory) -> ft.Control:
        return ft.Container(
            bgcolor=SURFACE,
            border_radius=ft.BorderRadius.all(16),
            padding=ft.Padding.symmetric(horizontal=10, vertical=6),
            content=ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(category.emoji, size=20),
                    ft.Text(category.name, expand=True, color=MUTED),
                    self._text_button("Restore", self._restore_category(category.id)),
                ],
            ),
        )

    def _edit_category_chip(self, category: SpendingCategory) -> ft.Container:
        selected = category.id == self._edit_category_id
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=10, vertical=8),
            border_radius=ft.BorderRadius.all(16),
            bgcolor=ft.Colors.with_opacity(0.16, category.color) if selected else SURFACE,
            border=ft.Border.all(1.5 if selected else 1, category.color if selected else LINE),
            ink=True,
            on_click=self._pick_edit_category(category.id),
            content=ft.Text(f"{category.emoji}  {category.name}", size=13, color=TEXT),
        )

    def _swatch(self, color: str) -> ft.Container:
        selected = color.upper() == self._form_color.upper()
        return ft.Container(
            width=36,
            height=36,
            bgcolor=color,
            border_radius=ft.BorderRadius.all(18),
            border=ft.Border.all(3 if selected else 0, TEXT),
            ink=True,
            on_click=self._pick_color(color),
        )

    def _choice_chip(self, label: str, *, selected: bool, on_click) -> ft.Container:
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=12, vertical=8),
            border_radius=ft.BorderRadius.all(16),
            bgcolor=ft.Colors.with_opacity(0.16, MINT) if selected else SURFACE,
            border=ft.Border.all(1.5 if selected else 1, MINT if selected else LINE),
            ink=True,
            on_click=on_click,
            content=ft.Text(label, size=13, weight=ft.FontWeight.W_600, color=TEXT),
        )

    def _empty_history(self) -> ft.Control:
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=8, vertical=28),
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
                controls=[
                    ft.Icon(icon=ft.Icons.NIGHTLIFE, size=36, color=MINT),
                    ft.Text("Nothing logged yet", size=18, weight=ft.FontWeight.W_700, color=TEXT),
                    ft.Text("The night is young.", size=13, color=MUTED),
                ],
            ),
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
                            bgcolor=MINT,
                            border_radius=ft.BorderRadius.all(10),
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
                        colors=[MINT, "#3DFFE0", "#C8FFD9"],
                    ),
                ),
            ],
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

    def _text_button(self, label: str, on_click) -> ft.TextButton:
        return ft.TextButton(
            content=ft.Text(label, size=13, weight=ft.FontWeight.W_600, color=MINT),
            on_click=on_click,
        )

    def _field(self, hint: str, **extra: object) -> ft.TextField:
        radius = ft.BorderRadius.all(16)
        return ft.TextField(
            hint_text=hint,
            filled=True,
            bgcolor=SURFACE,
            color=TEXT,
            cursor_color=MINT,
            border={
                ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                    border_radius=radius,
                    side=ft.BorderSide(width=1, color=LINE),
                ),
                ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                    border_radius=radius,
                    side=ft.BorderSide(width=1.5, color=MINT),
                ),
            },
            hint_style=ft.TextStyle(color=MUTED, size=15),
            text_style=ft.TextStyle(color=TEXT, size=16, weight=ft.FontWeight.W_600),
            content_padding=ft.Padding.symmetric(horizontal=14, vertical=12),
            **extra,  # type: ignore[arg-type]
        )

    def _build_nav(self) -> ft.NavigationBar:
        return ft.NavigationBar(
            selected_index=0,
            bgcolor="#100E18",
            indicator_color=ft.Colors.with_opacity(0.28, MINT),
            elevation=0,
            label_behavior=ft.NavigationBarLabelBehavior.ALWAYS_SHOW,
            destinations=[
                ft.NavigationBarDestination(icon=ft.Icons.HOME, label="Home"),
                ft.NavigationBarDestination(icon=ft.Icons.SAVINGS, label="Plans"),
                ft.NavigationBarDestination(icon=ft.Icons.CATEGORY, label="Categories"),
                ft.NavigationBarDestination(icon=ft.Icons.RECEIPT_LONG, label="History"),
                ft.NavigationBarDestination(icon=ft.Icons.SETTINGS, label="Settings"),
            ],
            on_change=self._on_nav,
        )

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
                duration=ft.Duration(milliseconds=4200),
                persist=False,
                action="Undo" if undo else None,
                on_action=_on_action if undo else None,
            )
        )

    def _remember_note(self, event: ft.Event[ft.TextField]) -> None:
        if event.control is self._note_field:
            self._draft_note = event.control.value or ""

    def _remember_amount(self, event: ft.Event[ft.TextField]) -> None:
        if event.control is self._amount_field:
            self._draft_amount = event.control.value or ""

    def _capture_draft(self) -> None:
        if self._note_field is not None and self._note_field.value:
            self._draft_note = self._note_field.value
        if self._amount_field is not None and self._amount_field.value:
            self._draft_amount = self._amount_field.value
        if self._plan_field is not None:
            self._plan_draft = self._plan_field.value or ""
        if self._night_field is not None:
            self._night_draft = self._night_field.value or ""

    def _set_error(self, message: str) -> None:
        if self._error is None:
            self._toast(message)
            return
        self._error.value = message
        self._error.visible = bool(message)


def _amount_text(cents: int) -> str:
    euros, remainder = divmod(cents, 100)
    if remainder == 0:
        return str(euros)
    return f"{euros}.{remainder:02d}"


async def main(page: ft.Page) -> None:
    await BudgetAnimalApp(page).mount()
