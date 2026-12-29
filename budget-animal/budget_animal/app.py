"""Budget Animal screens.

Home is this month plus quick entry. A date chip picks tonight, last night,
today, or another date. Plans holds the night limit (night-out categories
only) and the month limit (everything). Categories choose night or daily.
Settings holds language, notifications, privacy, and the data file.
"""

from __future__ import annotations

import asyncio
import base64
from dataclasses import replace
from datetime import date, datetime, timezone
from pathlib import Path

import flet as ft

from budget_animal import __version__
from budget_animal.analytics import clear_usage, record_event, usage_summary
from budget_animal.card import CounterLine, render_story_card
from budget_animal.crypto import encryption_status
from budget_animal.docs_plain import plain_doc
from budget_animal.feedback import FEEDBACK_URL
from budget_animal.display import (
    format_clock,
    group_by_night,
    month_label,
    night_heading,
    night_possessive,
    rounds_label,
    story_date_label,
)
from budget_animal.history import (
    HISTORY_PAGE_SIZE,
    filter_history,
    history_total_cents,
    months_in_history,
    paginate_history,
)
from budget_animal.kinds import (
    DAILY,
    NIGHT,
    alternate_date,
    chip_label,
    default_entry_date,
    last_night_date,
)
from budget_animal.i18n import t
from budget_animal.onboarding import (
    DEFAULT_MONTH_LIMIT_CENTS,
    DEFAULT_NIGHT_LIMIT_CENTS,
    ONBOARDING_FIRST_EXPENSE,
    ONBOARDING_LANGUAGE,
    ONBOARDING_LIMITS,
    clamp_onboarding_step,
    should_show_onboarding,
)
from budget_animal.ledger import HomeSnapshot, Ledger, LimitWarning, LogResult, Progress
from budget_animal.limits import LimitCrossing, LimitLevel, bar_fraction
from budget_animal.models import (
    QUICK_AMOUNT_EUROS,
    Expense,
    ExpenseError,
    RecurringExpense,
    SpendingCategory,
    format_eur,
    parse_amount_to_cents,
    parse_iso_date,
    parse_limit_to_cents,
)
from budget_animal.pin import PinError, PinStore
from budget_animal.months import month_key, shift_month
from budget_animal.privacy import erase_all_data, export_personal_data, restore_personal_data
from budget_animal.restore import RestoreError
from budget_animal.recap import build_recap
from budget_animal.reminders import (
    NOTIFICATION_PAYLOAD,
    can_schedule_on,
    notification_id,
    reminder_moment,
)
from budget_animal.paths import default_store_path, ui_prefs_path
from budget_animal.prefs import analytics_enabled, detect_device_language, load_ui_prefs, save_ui_prefs
from budget_animal.spinner import SpinningLogo, logo_image
from budget_animal.windows_launch import icon_path
from budget_animal.repository import JsonFileBudgetRepository, MissingEncryptionKeyError, RepositoryError
from budget_animal.theme import (
    COLOR_SWATCHES,
    DARK,
    FONT_FAMILY,
    LIGHT,
    RADIUS_LG,
    RADIUS_MD,
    RADIUS_SM,
    SPACE_LG,
    SPACE_MD,
    SPACE_SM,
    TYPE_BODY,
    TYPE_CAPTION,
    TYPE_DISPLAY,
    TYPE_SMALL,
    TYPE_TITLE,
    app_theme,
    canonical_category_color,
    palette_for,
    resolve_mode,
)

RECENT_LIMIT = 4
CONTENT_MAX_WIDTH = 480


class BudgetAnimalApp:
    def __init__(self, page: ft.Page, store_path: Path | None = None) -> None:
        self.page = page
        self.store_path = store_path or default_store_path()
        self._repo = JsonFileBudgetRepository(self.store_path)
        self._ledger = Ledger(self._repo)
        self._pin = PinStore(self.store_path)
        self._unlocked = not self._pin.enabled()
        prefs = load_ui_prefs(self.store_path)
        self._browser_language = self._read_browser_language()
        if ui_prefs_path(self.store_path).exists():
            self._lang = prefs["language"]
        else:
            self._lang = self._browser_language
        self._mode = prefs["theme"]
        self.p = palette_for(self._mode)
        self.selected_id = "drinks"
        self._history_query = ""
        self._history_kind = "all"
        self._history_category = ""
        self._history_year: int | None = None
        self._history_month: int | None = None
        self._history_limit = HISTORY_PAGE_SIZE
        self._history_search: ft.TextField | None = None
        self._history_results: ft.Column | None = None
        self._history_summary: ft.Text | None = None
        self._history_chips: ft.Row | None = None
        self._view_year: int | None = None
        self._view_month: int | None = None
        self._restore_draft = ""
        self._restore_bytes: bytes | None = None
        self._restore_ready = False
        self._recurring_name = ""
        self._recurring_amount = ""
        self._recurring_category = "other"
        self._file_picker: ft.FilePicker | None = None
        self._pin_draft = ""
        self._pin_confirm = ""
        self._pin_current = ""
        self._wipe_draft = ""
        self._pin_mode = "unlock"
        self._entry_night: date | None = None
        self._entry_kind: str | None = None
        self._today = date.today()
        self._share_counters = False
        self._counter_name = ""
        self._counter_emoji = ""
        self._notifications = None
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
        self._form_kind = NIGHT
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
        self._recovery_notice: str | None = None
        self._onboarding_step = ONBOARDING_LANGUAGE
        self._onboard_month = ""
        self._onboard_night = ""
        self._analytics_on = analytics_enabled(self.store_path)
        self._share_preview: Path | None = None
        self._toast_banner: ft.Control | None = None
        self._url_launcher: ft.UrlLauncher | None = None
        self._clipboard: ft.Clipboard | None = None
        self._pin_recovery = False
        self._busy_overlay: ft.Control | None = None
        self._busy_spinner: SpinningLogo | None = None
        self._busy_count = 0
        self._startup_spinner: SpinningLogo | None = None

    async def mount(self) -> None:
        self._apply_chrome()
        self._file_picker = ft.FilePicker()
        self._url_launcher = ft.UrlLauncher()
        self._clipboard = ft.Clipboard()
        self.page.services.append(self._file_picker)
        self.page.services.append(self._url_launcher)
        self.page.services.append(self._clipboard)
        self._show_startup_loader()
        if self._pin.enabled() and not self._unlocked:
            self._clear_startup_loader()
            self._show_pin_lock()
            return
        await self._boot()

    async def _boot(self) -> None:
        try:
            await self._ledger.categories()
        except MissingEncryptionKeyError:
            self._show_storage_error(self._t("missing_key"))
            return
        except RepositoryError as exc:
            self._show_storage_error(str(exc))
            return
        self._recovery_notice = self._ledger.recovery_notice
        settings = await self._ledger.settings()
        from budget_animal.paths import ui_prefs_path

        prefs = load_ui_prefs(self.store_path)
        if ui_prefs_path(self.store_path).exists():
            self._lang = prefs["language"]
        elif settings.comment_language == "el":
            self._lang = "el"
        else:
            self._lang = await self._detect_first_launch_language()
        launch_theme = self._launch_theme()
        self._mode = launch_theme or prefs["theme"]
        self.p = palette_for(self._mode)
        self._apply_chrome()
        save_ui_prefs(self.store_path, language=self._lang, theme=self._mode)
        self._analytics_on = analytics_enabled(self.store_path)
        self._track("app_open")

        self._prepare_notifications()
        if self._launch_wants_last_night():
            await self._select_last_night()
        self._nav = self._build_nav()
        self.page.navigation_bar = self._nav
        self._body = self._new_body()
        expenses = await self._ledger.expenses()
        force_onboarding = "onboarding=1" in self._launch_blob()
        if force_onboarding or should_show_onboarding(settings, expenses):
            self.page.navigation_bar = None
            self._nav = None
            await self._show_onboarding()
        else:
            if expenses and not settings.onboarding_completed:
                await self._patch_settings(onboarding_completed=True)
            if "screen=recap" in self._launch_blob():
                await self._show_recap()
            else:
                start_tab = self._launch_tab()
                if start_tab:
                    await self._open_tab(start_tab)
                else:
                    await self._show_home()
        self._clear_startup_loader()
        self.page.controls.clear()
        self.page.add(self._shell())

    def _apply_chrome(self) -> None:
        page = self.page
        page.title = "Budget Animal"
        page.theme_mode = ft.ThemeMode.DARK if self._mode == DARK else ft.ThemeMode.LIGHT
        theme = app_theme(self.p)
        page.theme = theme
        page.dark_theme = theme
        page.theme_animation_style = ft.AnimationStyle.no_animation()
        page.bgcolor = self.p.bg
        page.fonts = {
            FONT_FAMILY: "fonts/Nunito-Regular.ttf",
        }
        page.locale_configuration = ft.LocaleConfiguration(
            supported_locales=[ft.Locale("en"), ft.Locale("el")],
            current_locale=ft.Locale(self._lang if self._lang in {"en", "el"} else "en"),
        )
        page.padding = ft.Padding.all(0)
        page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        page.window.width = 420
        page.window.height = 880
        page.window.min_width = 360
        page.window.min_height = 640
        ico = icon_path()
        if ico.is_file():
            page.window.icon = str(ico.resolve())

    def _new_body(self) -> ft.Column:
        return ft.Column(
            spacing=16,
            scroll=ft.ScrollMode.AUTO,
            auto_scroll=False,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def _fresh_body(self) -> None:
        """New scroll view so a screen change starts at the top and taps match."""

        self._body = self._new_body()
        if self.page.controls:
            self.page.controls.clear()
            self.page.add(self._shell())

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

    def _show_startup_loader(self) -> None:
        self.page.controls.clear()
        self._startup_spinner = SpinningLogo(size=88)
        self.page.add(
            ft.SafeArea(
                content=ft.Container(
                    expand=True,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Column(
                        tight=True,
                        spacing=16,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            self._startup_spinner,
                            ft.Text(
                                "Budget Animal",
                                size=20,
                                weight=ft.FontWeight.W_700,
                                color=self.p.text,
                            ),
                            ft.Text(self._t("loading"), size=14, color=self.p.muted),
                        ],
                    ),
                )
            )
        )
        self.page.update()

    def _clear_startup_loader(self) -> None:
        spinner = self._startup_spinner
        self._startup_spinner = None
        if spinner is not None:
            spinner.spinning = False
            spinner.stop()

    def _show_busy(self) -> None:
        self._busy_count += 1
        if self._busy_overlay is not None:
            return
        spinner = SpinningLogo(size=72)
        overlay = ft.Container(
            expand=True,
            bgcolor=ft.Colors.with_opacity(0.62, "#0D0D0D"),
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                tight=True,
                spacing=12,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    spinner,
                    ft.Text(self._t("loading"), size=14, color="#F7F4FF"),
                ],
            ),
        )
        self._busy_spinner = spinner
        self._busy_overlay = overlay
        self.page.overlay.append(overlay)
        self.page.update()

    def _hide_busy(self) -> None:
        if self._busy_count > 0:
            self._busy_count -= 1
        if self._busy_count:
            return
        spinner = self._busy_spinner
        overlay = self._busy_overlay
        self._busy_spinner = None
        self._busy_overlay = None
        if spinner is not None:
            spinner.spinning = False
            spinner.stop()
        if overlay is not None and overlay in self.page.overlay:
            self.page.overlay.remove(overlay)
        self.page.update()

    def _show_storage_error(self, message: str) -> None:
        self._clear_startup_loader()
        self.page.controls.clear()
        self.page.add(
            ft.SafeArea(
                content=ft.Container(
                    padding=ft.Padding.all(24),
                    content=ft.Column(
                        spacing=12,
                        controls=[
                            self._wordmark(),
                            ft.Text(
                                self._t("couldnt_open"),
                                size=20,
                                weight=ft.FontWeight.W_700,
                                color=self.p.text,
                            ),
                            ft.Text(message, size=14, color=self.p.muted, selectable=True),
                            ft.Text(self._t("nothing_changed"), size=14, color=self.p.negative),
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
        self._fresh_body()
        view_year, view_month = self._viewed_month()
        home = await self._ledger.home(year=view_year, month=view_month)
        categories = await self._remember_categories()
        active = [category for category in categories if not category.archived]
        if active and self.selected_id not in {category.id for category in active}:
            self.selected_id = active[0].id
        selected = next((category for category in active if category.id == self.selected_id), None)
        accent = self.p.paint(selected.color) if selected is not None else self.p.primary
        self._sync_entry_date(selected.kind if selected is not None else NIGHT)
        settings = await self._ledger.settings()
        self._counter_cache = []
        if settings.counters_enabled and self._entry_kind == NIGHT and self._entry_night is not None:
            self._counter_cache = await self._ledger.counters_for(self._entry_night)
        expenses = await self._ledger.expenses()
        pace = await self._ledger.pace(year=view_year, month=view_month)
        comparison = await self._ledger.month_comparison(year=view_year, month=view_month)
        recent = await self._ledger.recent_amounts()
        recurring = await self._ledger.list_recurring()
        self._error = ft.Text("", size=13, color=self.p.negative, visible=False)
        self._amount_field = self._field(
            self._t("other_amount"),
            value=self._draft_amount,
            expand=True,
            keyboard_type=ft.KeyboardType.TEXT,
            text_input_action=ft.TextInputAction.DONE,
            on_change=self._remember_amount,
            on_blur=self._remember_amount,
            on_submit=self._add_custom,
        )
        self._note_field = self._field(
            self._t("note_optional"),
            value=self._draft_note,
            text_input_action=ft.TextInputAction.DONE,
            on_change=self._remember_note,
            on_blur=self._remember_note,
            on_submit=self._add_custom,
        )
        add_button = ft.Container(
            width=84,
            height=52,
            border_radius=ft.BorderRadius.all(RADIUS_MD),
            bgcolor=self.p.surface,
            border=ft.Border.all(1, self.p.line),
            alignment=ft.Alignment.CENTER,
            ink=True,
            on_click=self._add_custom,
            content=ft.Text(self._t("add"), size=TYPE_BODY, weight=ft.FontWeight.W_700, color=self.p.text),
        )
        tiles = [self._category_tile(category) for category in active]
        tiles.append(self._new_category_tile())
        chip_euros = list(QUICK_AMOUNT_EUROS)
        for cents in recent:
            euros = cents / 100
            if cents % 100 == 0 and int(euros) not in chip_euros:
                chip_euros.append(int(euros))
        controls: list[ft.Control] = [
            self._wordmark(),
        ]
        if self._recovery_notice:
            controls.append(self._notice_banner(self._recovery_notice))
        controls.append(self._month_nav(view_year, view_month))
        controls.append(self._kicker(self._t("log_round")))
        controls.append(
            ft.Text(self._t("tap_amount"), size=13, color=self.p.muted)
        )
        controls.append(
            ft.Row(
                wrap=True,
                spacing=8,
                run_spacing=8,
                alignment=ft.MainAxisAlignment.CENTER,
                controls=tiles,
            )
        )
        if not active:
            controls.append(ft.Text(self._t("need_category"), size=14, color=self.p.muted))
        else:
            controls.extend(
                [
                    ft.Row(
                        wrap=True,
                        spacing=8,
                        run_spacing=8,
                        alignment=ft.MainAxisAlignment.CENTER,
                        controls=[self._amount_chip(euros, accent) for euros in chip_euros],
                    ),
                    self._kicker(self._t("custom_amount")),
                    ft.Row(
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[self._amount_field, add_button],
                    ),
                    self._split_row(),
                    self._note_field,
                    self._date_chip(selected.kind if selected is not None else NIGHT),
                    self._counter_row(settings),
                    self._error,
                ]
            )
        controls.extend(
            [
                self._month_card(home, expenses, categories, pace, comparison),
                self._category_caps(home, expenses, categories),
                self._recurring_home(recurring),
                self._text_button(self._t("last_night_recap"), self._open_recap),
            ]
        )
        assert self._body is not None
        self._body.controls = controls

    async def _show_history(self) -> None:
        self._tab = 3
        self._screen = "history"
        self._fresh_body()
        self._amount_field = None
        self._note_field = None
        await self._remember_categories()
        expenses = await self._ledger.expenses()
        self._history_search = self._field(
            self._t("search"),
            value=self._history_query,
            on_change=self._on_history_search,
        )
        self._history_chips = ft.Row(
            wrap=True,
            spacing=8,
            run_spacing=8,
            controls=self._history_chip_controls(expenses),
        )
        self._history_summary = ft.Text("", size=TYPE_CAPTION, color=self.p.muted)
        self._history_results = ft.Column(spacing=8, controls=[])
        await self._fill_history_results()
        assert self._body is not None
        self._body.controls = [
            self._screen_title(self._t("history_title")),
            self._history_summary,
            self._history_search,
            self._history_chips,
            self._history_results,
        ]

    async def _show_plans(self) -> None:
        self._tab = 1
        self._screen = "plans"
        self._fresh_body()
        self._amount_field = None
        self._note_field = None
        home = await self._ledger.home()
        settings = await self._ledger.settings()
        remaining = None
        if home.night.limit_cents is not None:
            remaining = home.night.limit_cents - home.night.spent_cents
        counter_controls: list[ft.Control] = []
        if settings.counters_enabled and settings.counters_consented:
            tallies = await self._ledger.counters_for(home.tonight)
            if tallies:
                counter_controls.append(self._kicker(self._t("counters")))
                counter_controls.extend(
                    ft.Text(f"{item.emoji}  {item.name}  ×{count}", size=14, color=self.p.text)
                    for item, count in tallies
                )
        remaining_line = (
            ft.Text(
                f"{self._t('remaining')} {format_eur(remaining)}",
                size=14,
                color=self.p.level_color[home.night.level],
            )
            if remaining is not None
            else ft.Text(self._t("no_night_limit"), size=13, color=self.p.muted)
        )
        assert self._body is not None
        self._body.controls = [
            self._screen_title(self._t("plans_title")),
            self._progress_line(self._t("tonight"), home.night),
            remaining_line,
            ft.Text(self._t("night_limit_help"), size=13, color=self.p.muted),
            self._plan_row(home),
            *counter_controls,
            self._text_button(self._t("close_night"), self._open_recap),
            self._kicker(self._t("defaults")),
            ft.Text(self._t("limits_help"), size=13, color=self.p.muted),
            ft.Text(self._t("night_limit"), size=13, color=self.p.text),
            self._field(
                self._t("night_limit"),
                value=self._seed_limit_draft("night", settings.night_limit_cents),
                key="night-limit",
                on_change=self._remember_night_limit,
                on_blur=self._remember_night_limit,
            ),
            ft.Text(self._t("month_limit"), size=13, color=self.p.text),
            self._field(
                self._t("month_limit"),
                value=self._seed_limit_draft("month", settings.month_limit_cents),
                key="month-limit",
                on_change=self._remember_month_limit,
                on_blur=self._remember_month_limit,
            ),
            self._text_button(self._t("save_limits"), self._save_limits),
        ]

    async def _show_categories(self) -> None:
        self._tab = 2
        self._screen = "categories"
        self._fresh_body()
        self._amount_field = None
        self._note_field = None
        categories = await self._remember_categories()
        breakdown = {item[0].id: item for item in await self._ledger.category_breakdown()}
        active = [category for category in categories if not category.archived]
        archived = [category for category in categories if category.archived]
        controls: list[ft.Control] = [self._screen_title(self._t("categories_title"))]
        if not active:
            controls.append(ft.Text(self._t("no_categories"), size=13, color=self.p.muted))
        for index, category in enumerate(active):
            _cat, cents, percent = breakdown.get(category.id, (category, 0, 0))
            controls.append(self._category_admin_row(category, index, len(active), cents, percent))
        controls.append(self._text_button(self._t("add_category"), self._open_new_category))
        if archived:
            controls.append(self._kicker(self._t("archived")))
            controls.append(
                ft.Text(self._t("archived_help"), size=13, color=self.p.muted)
            )
            for category in archived:
                controls.append(self._archived_row(category))
        assert self._body is not None
        self._body.controls = controls

    async def _show_settings(self) -> None:
        self._tab = 4
        self._screen = "settings"
        self._fresh_body()
        self._amount_field = None
        self._note_field = None
        settings = await self._ledger.settings()
        pin_on = self._pin.enabled()
        enc = encryption_status(self.store_path)
        enc_label = self._t("encryption_on") if settings.encryption_enabled else self._t("encryption_off")
        if enc and enc not in {"on", "off", enc_label.casefold()}:
            enc_label = f"{enc_label}, {enc}"
        consent_line = (
            f"{self._t('consent_recorded')}: {settings.consent_timestamp}"
            if settings.consent_timestamp
            else self._privacy_copy(settings)
        )
        controls: list[ft.Control] = [
            self._screen_title(self._t("settings_title")),
            self._kicker(self._t("language")),
            ft.Text(self._t("language_help"), size=13, color=self.p.muted),
            ft.Row(
                spacing=8,
                controls=[
                    self._choice_chip(
                        "English",
                        selected=settings.comment_language != "el",
                        on_click=self._set_language("en"),
                    ),
                    self._choice_chip(
                        "Ελληνικά",
                        selected=settings.comment_language == "el",
                        on_click=self._set_language("el"),
                    ),
                ],
            ),
            self._kicker(self._t("appearance")),
            ft.Text(self._t("appearance_help"), size=TYPE_CAPTION, color=self.p.muted),
            ft.Row(
                spacing=8,
                controls=[
                    self._choice_chip(
                        self._t("theme_light"),
                        selected=self._mode != DARK,
                        on_click=self._set_theme(LIGHT),
                    ),
                    self._choice_chip(
                        self._t("theme_dark"),
                        selected=self._mode == DARK,
                        on_click=self._set_theme(DARK),
                    ),
                ],
            ),
            self._kicker(self._t("limits")),
            ft.Text(
                f"{self._t('night_limit')}: "
                f"{format_eur(settings.night_limit_cents) if settings.night_limit_cents else '—'}",
                size=14,
                color=self.p.text,
            ),
            ft.Text(
                f"{self._t('month_limit')}: "
                f"{format_eur(settings.month_limit_cents) if settings.month_limit_cents else '—'}",
                size=14,
                color=self.p.text,
            ),
            self._text_button(self._t("plans"), self._goto_plans),
            self._kicker(self._t("security")),
            ft.Text(self._t("pin_on") if pin_on else self._t("pin_off"), size=14, color=self.p.text),
            self._text_button(self._t("change_pin") if pin_on else self._t("enable_pin"), self._open_pin_setup),
            *(
                [self._text_button(self._t("disable_pin"), self._open_pin_disable)]
                if pin_on
                else []
            ),
            ft.Text(self._t("encryption_status", state=enc_label), size=14, color=self.p.text),
            ft.Row(
                spacing=8,
                controls=[
                    self._choice_chip(
                        self._t("on"),
                        selected=settings.encryption_enabled,
                        on_click=self._set_encryption(True),
                    ),
                    self._choice_chip(
                        self._t("off"),
                        selected=not settings.encryption_enabled,
                        on_click=self._set_encryption(False),
                    ),
                ],
            ),
            self._kicker(self._t("notifications")),
            ft.Text(self._t("notifications_help"), size=13, color=self.p.muted),
            ft.Row(
                spacing=8,
                controls=[
                    self._choice_chip(
                        self._t("on"),
                        selected=settings.notifications_enabled,
                        on_click=self._set_notifications(True),
                    ),
                    self._choice_chip(
                        self._t("off"),
                        selected=not settings.notifications_enabled,
                        on_click=self._set_notifications(False),
                    ),
                ],
            ),
            self._kicker(self._t("privacy_gdpr")),
            ft.Text(consent_line, size=13, color=self.p.muted),
            self._text_button(
                self._t("counters"),
                self._open_counters,
            ),
            *(
                [self._text_button(self._t("withdraw_consent"), self._withdraw_consent)]
                if settings.counters_consented
                else []
            ),
            self._text_button(self._t("export_data"), self._export_data),
            self._text_button(self._t("restore_backup"), self._open_restore),
            self._text_button(self._t("recurring"), self._open_recurring),
            self._text_button(self._t("delete_all"), self._open_wipe),
            ft.Text(self._t("responsible_use"), size=13, color=self.p.warning),
            self._text_button(self._t("privacy_policy"), self._show_privacy),
            self._text_button(self._t("terms"), self._show_terms),
            self._text_button(self._t("support"), self._show_support),
            self._kicker(self._t("feedback")),
            ft.Text(self._t("feedback_help"), size=13, color=self.p.muted),
            self._text_button(self._t("feedback"), self._open_feedback),
            self._kicker(self._t("analytics")),
            ft.Text(self._t("analytics_help"), size=13, color=self.p.muted),
            ft.Row(
                spacing=8,
                controls=[
                    self._choice_chip(
                        self._t("on"),
                        selected=self._analytics_on,
                        on_click=self._set_analytics(True),
                    ),
                    self._choice_chip(
                        self._t("off"),
                        selected=not self._analytics_on,
                        on_click=self._set_analytics(False),
                    ),
                ],
            ),
            *(
                [self._text_button(self._t("analytics_copy"), self._copy_usage)]
                if self._analytics_on
                else []
            ),
            self._text_button(self._t("replay_onboarding"), self._replay_onboarding),
            self._kicker(self._t("app_version")),
            ft.Text(f"{self._t('version_label')} {__version__}", size=14, color=self.p.text),
            self._kicker(self._t("advanced")),
            self._store_caption(),
        ]
        assert self._body is not None
        self._body.controls = controls

    async def _show_editor(self, expense: Expense) -> None:
        self._screen = "edit"
        self._fresh_body()
        self._editing = expense
        self._edit_night = expense.night_date
        self._edit_category_id = expense.category_id
        categories = await self._remember_categories()
        home = await self._ledger.home()
        choices = [category for category in categories if not category.archived]
        current = self._categories.get(expense.category_id)
        if current is not None and current.archived:
            choices = [current, *choices]
        self._edit_amount = self._field(self._t("amount"), value=_amount_text(expense.amount_cents))
        self._edit_note = self._field(self._t("note_optional"), value=expense.note)
        self._edit_date = self._field(self._t("night_date_hint"), value=expense.night_date.isoformat())
        assert self._body is not None
        self._body.controls = [
            self._kicker(self._t("edit_round")),
            ft.Text(
                night_heading(expense.night_date, tonight=home.tonight, language=self._lang),
                size=16,
                weight=ft.FontWeight.W_700,
                color=self.p.text,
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
            ft.Text(self._t("night_counts"), size=TYPE_CAPTION, color=self.p.muted),
            ft.Row(
                spacing=8,
                controls=[
                    self._text_button(self._t("back"), self._back_from_editor),
                    self._text_button(self._t("save"), self._save_edit),
                ],
            ),
        ]

    async def _show_category_form(self, category: SpendingCategory | None) -> None:
        self._screen = "category"
        self._fresh_body()
        if category is None:
            self._category_id_for_form = None
        else:
            self._category_id_for_form = category.id
            self._form_color = canonical_category_color(category.color)
        if category is not None:
            self._form_kind = category.kind
        self._form_name = self._field(self._t("name"), value="" if category is None else category.name)
        self._form_emoji = self._field(self._t("emoji"), value="" if category is None else category.emoji)
        limit_value = ""
        if category is not None and category.month_limit_cents:
            limit_value = _amount_text(category.month_limit_cents)
        self._form_limit = self._field(self._t("category_limit"), value=limit_value)
        assert self._body is not None
        self._body.controls = [
            self._kicker(self._t("new_category") if category is None else self._t("edit_category")),
            self._form_name,
            self._form_emoji,
            self._form_limit,
            self._kicker(self._t("type")),
            ft.Row(
                spacing=8,
                wrap=True,
                controls=[
                    self._choice_chip(
                        self._t("night_chip"),
                        selected=self._form_kind == NIGHT,
                        on_click=self._set_form_kind(NIGHT),
                    ),
                    self._choice_chip(
                        self._t("daily_chip"),
                        selected=self._form_kind == DAILY,
                        on_click=self._set_form_kind(DAILY),
                    ),
                ],
            ),
            ft.Text(
                self._t("kind_help"),
                size=12,
                color=self.p.muted,
            ),
            self._kicker(self._t("color")),
            ft.Row(
                wrap=True,
                spacing=8,
                run_spacing=8,
                controls=[self._swatch(color) for color in COLOR_SWATCHES],
            ),
            self._primary_button(self._t("save"), self._save_category_form),
            self._text_button(self._t("back"), self._back_from_category),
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
            category = self._categories.get(category_id)
            if category is not None and category.kind != self._entry_kind:
                self._entry_night = None
            self.selected_id = category_id
            if self._screen == "onboarding":
                await self._show_onboarding()
            else:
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
            self._toast(self._t("couldnt_save_unchanged"))
            return

        self._draft_note = ""
        self._draft_amount = ""
        saved = result.expense
        self._track("expense_logged")
        await self._schedule_after_night_log(saved)
        if self._screen == "onboarding":
            await self._complete_onboarding(apply_defaults=False)
            self.page.update()
            self._toast(self._logged_message(result), undo=self._undo_add(saved))
            return
        await self._show_home()
        self.page.update()
        self._toast(self._logged_message(result), undo=self._undo_add(saved))

    def _undo_add(self, expense: Expense):
        async def _undo() -> None:
            try:
                await self._ledger.delete(expense.id)
            except RepositoryError:
                self._toast(self._t("couldnt_undo"))
                return
            await self._refresh_current()
            self.page.update()

        return _undo

    async def _delete(self, expense_id: str) -> None:
        try:
            removed = await self._ledger.delete(expense_id)
        except RepositoryError:
            self._toast(self._t("couldnt_update_list"))
            return
        if removed is None:
            return
        await self._refresh_current()
        self.page.update()
        category = self._categories.get(removed.category_id)
        name = category.name.lower() if category is not None else self._t("round").lower()

        async def _undo() -> None:
            try:
                await self._ledger.restore(removed)
            except RepositoryError:
                self._toast(self._t("couldnt_restore_round"))
                return
            await self._refresh_current()
            self.page.update()

        self._toast(self._t("removed_amount", amount=format_eur(removed.amount_cents), name=name), undo=_undo)

    async def _scroll_body_top(self) -> None:
        if self._body is None:
            return
        try:
            await self._body.scroll_to(offset=0, duration=0)
        except Exception:
            return

    async def _refresh_entry_ui(self) -> None:
        if self._screen == "onboarding":
            await self._show_onboarding()
        else:
            await self._show_home()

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
        elif self._screen == "recap":
            await self._show_recap()
        elif self._screen == "consent":
            await self._show_consent()
        elif self._screen == "counters":
            await self._show_counters()
        elif self._screen == "counters-off":
            await self._show_counters_off()
        elif self._screen == "restore":
            await self._open_restore()
        elif self._screen == "recurring":
            await self._open_recurring()
        elif self._screen == "history" or self._tab == 3:
            await self._show_history()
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
            self._toast(self._t("couldnt_save_plan"))
            return
        self._plan_open = False
        await self._show_plans()
        self.page.update()

    async def _clear_plan(self, _event: ft.Event[ft.TextButton]) -> None:
        try:
            home = await self._ledger.home()
            await self._ledger.set_night_plan(home.tonight, "")
        except RepositoryError:
            self._toast(self._t("couldnt_clear_plan"))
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
        await self._refresh_entry_ui()
        self.page.update()

    async def _apply_night_text(self, _event: ft.Event[ft.Control]) -> None:
        raw = self._night_field.value if self._night_field is not None else ""
        try:
            chosen = parse_iso_date(raw or "")
            if chosen > self._today:
                raise ExpenseError(self._t("date_future"))
        except ExpenseError as exc:
            self._set_error(str(exc))
            self.page.update()
            return
        self._capture_draft()
        self._entry_night = chosen
        self._night_open = False
        await self._refresh_entry_ui()
        self.page.update()

    def _set_language(self, language: str):
        async def _on_click(_event: ft.Event[ft.Container]) -> None:
            await self._patch_settings(comment_language=language)
            self._lang = language
            save_ui_prefs(self.store_path, language=language, theme=self._mode)
            if self._screen == "onboarding":
                await self._show_onboarding()
                self.page.update()
                return
            if self._nav is not None:
                self.page.navigation_bar = self._build_nav()
                self._nav = self.page.navigation_bar
                self._nav.selected_index = 4
            await self._show_settings()
            self.page.update()

        return _on_click

    def _set_notifications(self, enabled: bool):
        async def _on_click(_event: ft.Event[ft.Container]) -> None:
            await self._patch_settings(notifications_enabled=enabled)
            await self._show_settings()
            self.page.update()

        return _on_click

    async def _patch_settings(self, **changes: object) -> None:
        try:
            current = await self._ledger.settings()
            await self._ledger.save_settings(replace(current, **changes))
        except (ExpenseError, RepositoryError) as exc:
            self._toast(str(exc) if isinstance(exc, ExpenseError) else self._t("couldnt_save"))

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
                replace(
                    current,
                    night_limit_cents=night_limit,
                    month_limit_cents=month_limit,
                )
            )
        except ExpenseError as exc:
            self._toast(str(exc))
            return
        except RepositoryError:
            self._toast(self._t("couldnt_save_limits"))
            return
        await self._show_plans()
        self.page.update()
        self._toast(self._t("limits_saved"))

    def _find_field(self, key: str) -> ft.TextField:
        assert self._body is not None
        for control in self._walk(self._body):
            if isinstance(control, ft.TextField) and control.key == key:
                return control
        raise ExpenseError(self._t("field_missing"))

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
            self._toast(self._t("couldnt_save_round"))
            return
        await self._schedule_after_night_log(result.expense)
        await self._show_history()
        self.page.update()
        self._toast(self._logged_message(result, verb=self._t("verb_updated")))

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
        self._form_kind = NIGHT
        await self._show_category_form(None)
        self.page.update()

    async def _open_new_from_home(self, _event: ft.Event[ft.Container]) -> None:
        self._capture_draft()
        self._form_return_tab = 0
        self._form_color = COLOR_SWATCHES[0]
        self._form_kind = NIGHT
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
            limit = parse_limit_to_cents(getattr(self, "_form_limit", None).value or "" if getattr(self, "_form_limit", None) else "")
            if self._category_id_for_form is None:
                await self._ledger.add_category(
                    name=name,
                    emoji=emoji,
                    color=self._form_color,
                    kind=self._form_kind,
                    month_limit_cents=limit,
                )
            else:
                await self._ledger.update_category(
                    self._category_id_for_form,
                    name=name,
                    emoji=emoji,
                    color=self._form_color,
                    kind=self._form_kind,
                    month_limit_cents=limit,
                )
        except ExpenseError as exc:
            self._toast(str(exc))
            return
        except RepositoryError:
            self._toast(self._t("couldnt_save_category"))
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
                    kind=self._form_kind,
                    archived=draft.archived,
                )
            elif (self._form_name.value or "") or (self._form_emoji.value or ""):
                draft = SpendingCategory(
                    id="draft",
                    name=self._form_name.value or "",
                    emoji=self._form_emoji.value or "",
                    color=color,
                    position=0,
                    kind=self._form_kind,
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
                self._toast(self._t("archived_toast"))
            else:
                self._toast(self._t("removed_toast"))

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

    def _logged_message(self, result: LogResult, verb: str | None = None) -> str:
        category = self._categories.get(result.expense.category_id)
        name = category.name.lower() if category is not None else self._t("round").lower()
        message = self._t(
            "logged_line",
            amount=format_eur(result.expense.amount_cents),
            name=name,
            verb=verb or self._t("verb_logged"),
        )
        if result.warnings:
            tonight = self._current_tonight_fallback(result)
            extra = ", ".join(self._warning_line(warning, tonight) for warning in result.warnings)
            message = f"{message}. {extra}"
        return message

    def _current_tonight_fallback(self, result: LogResult) -> date:
        for warning in result.warnings:
            if warning.night is not None and warning.scope == "night":
                return warning.night
        return result.expense.night_date

    def _warning_line(self, warning: LimitWarning, tonight: date) -> str:
        kind = self._t("warn_over") if warning.crossing == LimitCrossing.OVER else self._t("warn_near")
        if warning.scope == "night" and warning.night is not None:
            label = night_possessive(warning.night, tonight=tonight, language=self._lang)
        elif warning.year is not None and warning.month is not None:
            label = self._t("label_the_month", month=month_label(warning.year, warning.month, self._lang))
        else:
            label = self._t("label_the")
        return self._t(
            "warn_limit",
            kind=kind,
            label=label,
            spent=format_eur(warning.spent_cents),
            limit=format_eur(warning.limit_cents),
        )

    def _progress_line(self, title: str, progress: Progress) -> ft.Control:
        color = self.p.level_color[progress.level]
        if progress.limit_cents is None:
            amount = format_eur(progress.spent_cents)
            detail = self._t("no_limit")
        else:
            amount = f"{format_eur(progress.spent_cents)} / {format_eur(progress.limit_cents)}"
            detail = {LimitLevel.OK: self._t("on_track"), LimitLevel.NEAR: self._t("near_limit"), LimitLevel.OVER: self._t("over_limit")}[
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
            controls.append(ft.Text(detail, size=12, color=self.p.muted))
        else:
            controls.append(
                ft.ProgressBar(value=fraction, color=color, bgcolor=self.p.track, bar_height=8)
            )
            controls.append(ft.Text(detail, size=12, color=color))
        return ft.Column(spacing=4, controls=controls)

    def _plan_row(self, home: HomeSnapshot) -> ft.Control:
        if home.using_plan and home.night.limit_cents is not None:
            label = self._t("tonight_plan", amount=format_eur(home.night.limit_cents))
        elif home.night.limit_cents is not None:
            label = self._t("night_limit_value", amount=format_eur(home.night.limit_cents))
        else:
            label = self._t("no_night_limit")
        controls: list[ft.Control] = [
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(label, size=14, color=self.p.text),
                    self._text_button(self._t("change") if home.night.limit_cents is not None else self._t("set"), self._toggle_plan),
                ],
            )
        ]
        if self._plan_open:
            self._plan_field = self._field(self._t("tonight_only"), value=self._plan_draft)
            controls.append(self._plan_field)
            controls.append(
                ft.Row(
                    spacing=8,
                    controls=[
                        self._text_button(self._t("save_plan"), self._save_plan),
                        self._text_button(self._t("use_default"), self._clear_plan),
                    ],
                )
            )
        return ft.Column(spacing=8, controls=controls)

    def _sync_entry_date(self, kind: str) -> None:
        now = datetime.now(timezone.utc)
        zone = datetime.now().astimezone().tzinfo or timezone.utc
        self._today = now.astimezone(zone).date()
        if self._entry_night is None or self._entry_kind != kind:
            self._entry_night = default_entry_date(kind, now, zone)
            self._entry_kind = kind

    def _date_chip(self, kind: str) -> ft.Control:
        chosen = self._entry_night or self._today
        label = chip_label(kind, chosen, self._today, self._lang)
        note = self._t("night_out") if kind == NIGHT else self._t("daily_only")
        controls: list[ft.Control] = [
            ft.Row(
                wrap=True,
                spacing=8,
                run_spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=14, vertical=8),
                        border_radius=ft.BorderRadius.all(16),
                        bgcolor=ft.Colors.with_opacity(0.22, self.p.primary),
                        border=ft.Border.all(1, self.p.primary),
                        ink=True,
                        on_click=self._flip_date,
                        content=ft.Text(label, size=14, weight=ft.FontWeight.W_700, color=self.p.text),
                    ),
                    self._text_button(self._t("other_date"), self._toggle_night),
                ],
            ),
            ft.Text(note, size=12, color=self.p.muted),
        ]
        if self._night_open:
            self._night_field = self._field(
                "2026-12-13",
                value=self._night_draft or chosen.isoformat(),
                label=self._t("date_label"),
                on_submit=self._apply_night_text,
            )
            controls.append(self._night_field)
            controls.append(self._primary_button(self._t("use_date"), self._apply_night_text))
        return ft.Column(spacing=6, controls=controls)

    def _counter_row(self, settings) -> ft.Control:
        if not settings.counters_enabled or self._entry_kind != NIGHT:
            return ft.Container()
        night = self._entry_night or self._today
        # Filled after the await in _show_home via the cached types.
        types = getattr(self, "_counter_cache", [])
        chips = [
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                border_radius=ft.BorderRadius.all(16),
                bgcolor=self.p.surface,
                border=ft.Border.all(1, self.p.line),
                ink=True,
                on_click=self._bump(item.id, night),
                content=ft.Text(f"{item.emoji}  {item.name}  ×{count}  +1", size=13, color=self.p.text),
            )
            for item, count in types
        ]
        if not chips:
            chips.append(ft.Text(self._t("no_counters_yet"), size=13, color=self.p.muted))
        return ft.Column(
            spacing=8,
            controls=[
                self._kicker(self._t("counters")),
                ft.Row(wrap=True, spacing=8, run_spacing=8, controls=chips),
            ],
        )

    async def _flip_date(self, _event: ft.Event[ft.Container]) -> None:
        self._capture_draft()
        kind = self._entry_kind or NIGHT
        chosen = self._entry_night or self._today
        self._entry_night = alternate_date(kind, chosen, self._today)
        self._entry_kind = kind
        await self._refresh_entry_ui()
        self.page.update()

    def _set_form_kind(self, kind: str):
        async def _on_click(_event: ft.Event[ft.Container]) -> None:
            name = self._form_name.value or ""
            emoji = self._form_emoji.value or ""
            self._form_kind = kind
            current = self._categories.get(self._category_id_for_form or "")
            if current is None:
                await self._show_category_form(None)
                self._form_name.value = name
                self._form_emoji.value = emoji
            else:
                await self._show_category_form(
                    replace(current, name=name or current.name, emoji=emoji or current.emoji, kind=kind, color=self._form_color)
                )
            self.page.update()

        return _on_click

    def _bump(self, counter_id: str, night: date):
        async def _on_click(_event: ft.Event[ft.Container]) -> None:
            try:
                await self._ledger.bump_counter(counter_id, night)
            except (ExpenseError, RepositoryError) as exc:
                self._toast(str(exc) if isinstance(exc, ExpenseError) else self._t("couldnt_save_count"))
                return
            await self._show_home()
            self.page.update()

        return _on_click

    async def _open_recap(self, _event: ft.Event[ft.Control] | None = None) -> None:
        self._capture_draft()
        self._track("recap_opened")
        await self._show_recap()
        self.page.update()

    async def _show_recap(self) -> None:
        self._screen = "recap"
        self._fresh_body()
        zone = datetime.now().astimezone().tzinfo or timezone.utc
        night = last_night_date(datetime.now(timezone.utc), zone)
        settings = await self._ledger.settings()
        categories = await self._remember_categories()
        expenses = await self._ledger.expenses()
        progress = await self._ledger.night_progress(night)
        recap = build_recap(
            expenses=expenses,
            categories=categories,
            night=night,
            limit_cents=progress.limit_cents,
            language=settings.comment_language,
        )
        self._recap = recap
        rows: list[ft.Control] = []
        if not recap.slices:
            rows.append(ft.Text(self._t("no_night_spending"), size=14, color=self.p.muted))
            rows.append(ft.Text(self._t("recap_empty_cta"), size=13, color=self.p.muted))
        for item in recap.slices:
            rows.append(
                ft.Row(
                    controls=[
                        ft.Text(f"{item.emoji}  {item.name}", expand=True, color=self.p.text),
                        ft.Text(f"{item.percent}%", color=self.p.text, weight=ft.FontWeight.W_700),
                    ]
                )
            )
        if progress.limit_cents is None:
            versus = self._t("night_out_no_limit", amount=format_eur(recap.total_cents))
        else:
            versus = self._t("night_out_vs_limit", spent=format_eur(recap.total_cents), limit=format_eur(progress.limit_cents))
        counter_lines: list[ft.Control] = []
        if settings.counters_enabled:
            tallies = await self._ledger.counters_for(night)
            if tallies:
                counter_lines.append(self._kicker(self._t("counters")))
                counter_lines.extend(
                    ft.Text(f"{item.emoji}  {item.name}  ×{count}", size=14, color=self.p.text)
                    for item, count in tallies
                    if count
                )
                if len(counter_lines) == 1:
                    counter_lines.append(ft.Text(self._t("nothing_counted"), size=13, color=self.p.muted))
        title = recap.title_el if settings.comment_language == "el" else recap.title_en
        assert self._body is not None
        self._body.controls = [
            self._screen_title(self._t("last_night")),

            ft.Text(story_date_label(night, self._lang), size=TYPE_CAPTION, color=self.p.muted),
            ft.Text(title, size=28, weight=ft.FontWeight.W_700, color=self.p.text),
            ft.Text(versus, size=14, color=self.p.level_color[progress.level]),
            *rows,
            ft.Text(recap.comment, size=16, color=self.p.text),
            *counter_lines,
            self._kicker(self._t("share_card")),
            ft.Text(self._t("share_help"), size=12, color=self.p.muted),
            ft.Row(
                wrap=True,
                controls=[
                    self._choice_chip(
                        self._t("include_counters_on") if self._share_counters else self._t("include_counters_off"),
                        selected=self._share_counters,
                        on_click=self._toggle_share_counters,
                    )
                ],
            ),
            self._primary_button(self._t("share_card"), self._share_card),
            *([preview] if (preview := self._share_preview_image()) is not None else []),
            self._text_button(self._t("back"), self._back_home),
        ]

    async def _toggle_share_counters(self, _event: ft.Event[ft.Container]) -> None:
        self._share_counters = not self._share_counters
        await self._show_recap()
        self.page.update()

    async def _share_card(self, _event: ft.Event[ft.Control] | None = None) -> None:
        recap = getattr(self, "_recap", None)
        if recap is None:
            return
        self._track("share_card")
        settings = await self._ledger.settings()
        counters: tuple[CounterLine, ...] = ()
        if self._share_counters and settings.counters_enabled:
            counters = tuple(
                CounterLine(item.emoji, item.name, count)
                for item, count in await self._ledger.counters_for(recap.night)
                if count
            )
        path = self.store_path.parent / "cards" / f"{recap.night.isoformat()}.png"
        self._show_busy()
        try:
            render_story_card(
                recap,
                path,
                language=settings.comment_language,
                counters=counters,
                mode=self._mode,
            )
        except (OSError, ValueError) as exc:
            self._hide_busy()
            self._toast(str(exc))
            return
        self._hide_busy()
        shared = await self._try_share(path)
        self._share_preview = path
        await self._show_recap()
        self.page.update()
        if shared:
            self._toast(self._t("share_opened"))
        elif self._is_web():
            self._toast(self._t("share_saved_web"))
        else:
            self._toast(self._t("share_saved", path=path))

    async def _try_share(self, path: Path) -> bool:
        if self._is_web() or not can_schedule_on(self._platform_name(), web=False):
            return False
        try:
            share = ft.Share()
            await share.share_files(
                [ft.ShareFile.from_path(str(path), name=path.name)],
                title="Budget Animal",
            )
        except Exception:
            return False
        return True

    async def _back_home(self, _event: ft.Event[ft.Control] | None = None) -> None:
        await self._show_home()
        self.page.update()

    async def _open_counters(self, _event: ft.Event[ft.Control] | None = None) -> None:
        settings = await self._ledger.settings()
        if not settings.counters_consented:
            await self._show_consent()
        elif not settings.counters_enabled:
            try:
                await self._ledger.set_counters_enabled(True)
            except (ExpenseError, RepositoryError) as exc:
                self._toast(str(exc) if isinstance(exc, ExpenseError) else self._t("couldnt_save"))
                return
            await self._show_counters()
        else:
            await self._show_counters()
        self.page.update()

    async def _show_consent(self) -> None:
        self._screen = "consent"
        assert self._body is not None
        self._body.controls = [
            self._screen_title(self._t("counters")),
            ft.Text(self._t("counters_consent_title"), size=22, weight=ft.FontWeight.W_700, color=self.p.text),
            ft.Text(self._t("responsible_use"), size=14, weight=ft.FontWeight.W_700, color=self.p.warning),
            ft.Text(self._t("counters_consent_body"), size=15, color=self.p.text),
            self._text_button(self._t("consent_yes"), self._accept_counters),
            self._text_button(self._t("not_now"), self._back_settings),
        ]

    async def _accept_counters(self, _event: ft.Event[ft.Control]) -> None:
        try:
            await self._ledger.consent_counters()
        except RepositoryError:
            self._toast(self._t("couldnt_save"))
            return
        await self._show_counters()
        self.page.update()

    async def _show_counters(self) -> None:
        self._screen = "counters"
        types = await self._ledger.list_counter_types()
        rows: list[ft.Control] = [
            self._screen_title(self._t("counters")),
            ft.Text(self._t("responsible_use"), size=13, color=self.p.warning),
            ft.Text(self._t("counts_help"), size=13, color=self.p.muted),
        ]
        if not types:
            rows.append(ft.Text(self._t("no_counts_yet"), size=14, color=self.p.muted))
        for item in types:
            rows.append(
                ft.Row(
                    controls=[
                        ft.Text(f"{item.emoji}  {item.name}", expand=True, color=self.p.text),
                        self._text_button(self._t("remove"), self._remove_counter(item.id)),
                    ]
                )
            )
        self._counter_name_field = self._field(self._t("name"), value=self._counter_name)
        self._counter_emoji_field = self._field(self._t("emoji"), value=self._counter_emoji)
        rows.extend(
            [
                self._counter_name_field,
                self._counter_emoji_field,
                self._text_button(self._t("add_counter"), self._add_counter),
                self._text_button(self._t("turn_off_counters"), self._show_counters_off_click),
                self._text_button(self._t("back"), self._back_settings),
            ]
        )
        assert self._body is not None
        self._body.controls = rows

    async def _show_counters_off_click(self, _event: ft.Event[ft.Control]) -> None:
        await self._show_counters_off()
        self.page.update()

    async def _show_counters_off(self) -> None:
        self._screen = "counters-off"
        assert self._body is not None
        self._body.controls = [
            self._screen_title(self._t("counters")),
            ft.Text(self._t("turn_off_title"), size=22, weight=ft.FontWeight.W_700, color=self.p.text),
            ft.Text(self._t("turn_off_body"), size=TYPE_SMALL, color=self.p.muted),
            self._text_button(self._t("turn_off_delete"), self._disable_counters(True)),
            self._text_button(self._t("turn_off_keep"), self._disable_counters(False)),
            self._text_button(self._t("cancel"), self._back_settings),
        ]

    def _disable_counters(self, delete_data: bool):
        async def _on_click(_event: ft.Event[ft.Control]) -> None:
            try:
                await self._ledger.set_counters_enabled(False, delete_data=delete_data)
            except (ExpenseError, RepositoryError) as exc:
                self._toast(str(exc) if isinstance(exc, ExpenseError) else self._t("couldnt_save"))
                return
            await self._show_settings()
            self.page.update()

        return _on_click

    def _remove_counter(self, counter_id: str):
        async def _on_click(_event: ft.Event[ft.Control]) -> None:
            try:
                await self._ledger.remove_counter_type(counter_id)
            except RepositoryError:
                self._toast(self._t("couldnt_remove"))
                return
            await self._show_counters()
            self.page.update()

        return _on_click

    async def _add_counter(self, _event: ft.Event[ft.Control]) -> None:
        name = self._counter_name_field.value or ""
        emoji = self._counter_emoji_field.value or ""
        self._counter_name = ""
        self._counter_emoji = ""
        try:
            await self._ledger.add_counter_type(name=name, emoji=emoji)
        except ExpenseError as exc:
            self._counter_name = name
            self._counter_emoji = emoji
            self._toast(str(exc))
            return
        except RepositoryError:
            self._toast(self._t("couldnt_save_counter"))
            return
        await self._show_counters()
        self.page.update()

    async def _back_settings(self, _event: ft.Event[ft.Control] | None = None) -> None:
        await self._show_settings()
        self.page.update()

    def _privacy_copy(self, settings) -> str:
        if settings.counters_enabled:
            return self._t("privacy_counters_on")
        if settings.counters_consented:
            return self._t("privacy_counters_saved")
        return self._t("privacy_counters_off")

    def _prepare_notifications(self) -> None:
        if not can_schedule_on(self._platform_name(), web=self._is_web()):
            self._notifications = None
            return
        try:
            from flet_notifications import Notifications
        except Exception:
            self._notifications = None
            return
        self._notifications = Notifications(on_tap=self._on_notification)

    async def _on_notification(self, event) -> None:
        payload = getattr(event, "payload", "") or ""
        if payload != NOTIFICATION_PAYLOAD:
            return
        await self._select_last_night()
        await self._show_home()
        self.page.update()

    def _launch_wants_last_night(self) -> bool:
        route = str(getattr(self.page, "route", "") or "")
        query = getattr(self.page, "query", None)
        blob = f"{route} {query}".lower()
        return "last-night" in blob or NOTIFICATION_PAYLOAD in blob

    async def _select_last_night(self) -> None:
        categories = await self._ledger.active_categories()
        night = next((item for item in categories if item.kind == NIGHT), None)
        if night is not None:
            self.selected_id = night.id
        zone = datetime.now().astimezone().tzinfo or timezone.utc
        self._entry_kind = NIGHT
        self._entry_night = last_night_date(datetime.now(timezone.utc), zone)

    async def _schedule_after_night_log(self, expense: Expense) -> None:
        category = self._categories.get(expense.category_id)
        if category is None or category.kind != NIGHT:
            return
        progress = await self._ledger.night_progress(expense.night_date)
        first = progress.spent_cents == expense.amount_cents
        tonight = expense.night_date == self._today
        if not first and not tonight:
            return
        await self._schedule_reminder(expense.night_date)

    async def _schedule_reminder(self, night: date) -> None:
        settings = await self._ledger.settings()
        if not settings.notifications_enabled:
            return
        notes = self._notifications
        if notes is None or not can_schedule_on(self._platform_name(), web=self._is_web()):
            return
        zone = datetime.now().astimezone().tzinfo or timezone.utc
        moment = reminder_moment(night, datetime.now(timezone.utc), zone)
        if moment is None:
            return
        try:
            await notes.schedule(
                id=notification_id(night),
                title="Budget Animal",
                body=self._t("reminder_body"),
                when=moment,
                payload=NOTIFICATION_PAYLOAD,
            )
        except Exception:
            return

    def _platform_name(self) -> str:
        platform = getattr(self.page, "platform", None)
        return str(getattr(platform, "value", None) or getattr(platform, "name", None) or platform or "")

    def _is_web(self) -> bool:
        return bool(getattr(self.page, "web", False))

    def _viewed_month(self) -> tuple[int, int]:
        today = date.today()
        year = self._view_year or today.year
        month = self._view_month or today.month
        return year, month

    def _month_nav(self, year: int, month: int) -> ft.Control:
        today = date.today()
        can_next = (year, month) < (today.year, today.month)
        return ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                self._text_button(self._t("prev_month"), self._shift_home_month(-1)),
                ft.Text(month_label(year, month, self._lang), size=14, weight=ft.FontWeight.W_700, color=self.p.text),
                self._text_button(self._t("next_month"), self._shift_home_month(1) if can_next else None),
            ],
        )

    def _shift_home_month(self, delta: int):
        async def _on_click(_event: ft.Event[ft.Control] | None = None) -> None:
            year, month = self._viewed_month()
            year, month = shift_month(year, month, delta)
            today = date.today()
            if (year, month) > (today.year, today.month):
                return
            self._view_year = year
            self._view_month = month
            await self._show_home()
            self.page.update()

        return _on_click

    def _comparison_line(self, current: int, previous: int) -> ft.Control:
        if current == previous:
            text = self._t("vs_last_month_same")
        elif current > previous:
            text = self._t("vs_last_month_more", amount=format_eur(current - previous))
        else:
            text = self._t("vs_last_month_less", amount=format_eur(previous - current))
        return ft.Text(text, size=TYPE_CAPTION, color=self.p.muted)

    def _category_caps(
        self,
        home: HomeSnapshot,
        expenses: list[Expense],
        categories: list[SpendingCategory],
    ) -> ft.Control:
        capped = [category for category in categories if not category.archived and category.month_limit_cents]
        if not capped:
            return ft.Container()
        totals: dict[str, int] = {}
        for expense in expenses:
            if expense.night_date.year == home.month_year and expense.night_date.month == home.month:
                totals[expense.category_id] = totals.get(expense.category_id, 0) + expense.amount_cents
        rows: list[ft.Control] = [self._kicker(self._t("category_caps"))]
        for category in capped:
            spent = totals.get(category.id, 0)
            limit = category.month_limit_cents or 0
            level = LimitLevel.OVER if spent >= limit else (LimitLevel.NEAR if spent * 10 >= limit * 8 else LimitLevel.OK)
            color = self.p.level_color[level]
            label = {
                LimitLevel.OK: self._t("on_track"),
                LimitLevel.NEAR: self._t("near_limit"),
                LimitLevel.OVER: self._t("over_limit"),
            }[level]
            fraction = bar_fraction(spent, limit) or 0
            rows.append(
                ft.Column(
                    spacing=4,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(f"{category.emoji} {category.name}", size=13, color=self.p.text),
                                ft.Text(
                                    f"{format_eur(spent)} / {format_eur(limit)}",
                                    size=12,
                                    weight=ft.FontWeight.W_700,
                                    color=color,
                                ),
                            ],
                        ),
                        ft.ProgressBar(value=fraction, color=color, bgcolor=self.p.track, bar_height=8),
                        ft.Text(label, size=12, color=color),
                    ],
                )
            )
        return ft.Column(spacing=8, controls=rows)

    def _recurring_home(self, items: list[RecurringExpense]) -> ft.Control:
        if not items:
            return ft.Container()
        today = date.today()
        key = month_key(today.year, today.month)
        rows: list[ft.Control] = [self._kicker(self._t("recurring"))]
        for item in items:
            logged = item.last_logged_month == key
            rows.append(
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text(f"{item.name}  {format_eur(item.amount_cents)}", size=13, color=self.p.text, expand=True),
                        self._text_button(
                            self._t("logged_month") if logged else self._t("log_month"),
                            None if logged else self._log_recurring(item.id),
                        ),
                    ],
                )
            )
        return ft.Column(spacing=6, controls=rows)

    def _log_recurring(self, recurring_id: str):
        async def _on_click(_event: ft.Event[ft.Control] | None = None) -> None:
            try:
                result = await self._ledger.log_recurring(recurring_id)
            except ExpenseError as exc:
                self._toast(str(exc))
                return
            except RepositoryError:
                self._toast(self._t("couldnt_save_unchanged"))
                return
            await self._show_home()
            self.page.update()
            self._toast(self._logged_message(result), undo=self._undo_add(result.expense))

        return _on_click

    def _split_row(self) -> ft.Control:
        return ft.Row(
            spacing=8,
            controls=[
                ft.Text(self._t("split_bill"), size=12, color=self.p.muted),
                self._text_button("÷2", self._split_amount(2)),
                self._text_button("÷3", self._split_amount(3)),
                self._text_button("÷4", self._split_amount(4)),
            ],
        )

    def _split_amount(self, parts: int):
        async def _on_click(_event: ft.Event[ft.Control] | None = None) -> None:
            raw = self._amount_field.value if self._amount_field is not None else self._draft_amount
            try:
                cents = parse_amount_to_cents(raw or "")
            except ExpenseError as exc:
                self._set_error(str(exc))
                self.page.update()
                return
            share = cents // parts
            if share <= 0:
                self._set_error(self._t("couldnt_save"))
                self.page.update()
                return
            text = _amount_text(share)
            self._draft_amount = text
            if self._amount_field is not None:
                self._amount_field.value = text
            self.page.update()

        return _on_click

    def _month_card(
        self,
        home: HomeSnapshot,
        expenses: list[Expense],
        categories: list[SpendingCategory],
        pace=None,
        comparison: tuple[int, int] | None = None,
    ) -> ft.Control:
        progress = home.month_progress
        color = self.p.level_color[progress.level]
        if progress.limit_cents is None:
            detail = self._t("no_month_limit")
        else:
            detail = {
                LimitLevel.OK: self._t("on_track"),
                LimitLevel.NEAR: self._t("near_limit"),
                LimitLevel.OVER: self._t("over_limit"),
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
                        ft.Text(category.name, expand=True, size=14, color=self.p.text),
                        ft.Text(
                            format_eur(cents),
                            size=TYPE_SMALL,
                            weight=ft.FontWeight.W_700,
                            color=self.p.text,
                        ),
                    ],
                )
            )
        if not rows:
            rows.append(ft.Text(self._t("empty_home"), size=13, color=self.p.muted))
        body: list[ft.Control] = [
            self._kicker(month_label(home.month_year, home.month, self._lang)),
            ft.Text(
                format_eur(progress.spent_cents),
                style=ft.TextStyle(size=TYPE_DISPLAY, weight=ft.FontWeight.W_700, color=self.p.text, font_family=FONT_FAMILY),
            ),
        ]
        if comparison is not None:
            body.append(self._comparison_line(comparison[0], comparison[1]))
        fraction = bar_fraction(progress.spent_cents, progress.limit_cents)
        if fraction is None:
            body.append(ft.Text(detail, size=TYPE_CAPTION, color=self.p.muted))
        else:
            body.append(
                ft.Text(
                    f"{self._t('spent_of_limit', spent=format_eur(progress.spent_cents), limit=format_eur(progress.limit_cents))}  {detail}",
                    size=TYPE_CAPTION,
                    color=color,
                )
            )
            body.append(ft.ProgressBar(value=fraction, color=color, bgcolor=self.p.track, bar_height=8))
        if pace is not None and pace.pace_level != LimitLevel.NONE:
            pace_color = self.p.level_color[pace.pace_level if pace.pace_level != LimitLevel.NONE else LimitLevel.OK]
            pace_label = {
                LimitLevel.OK: self._t("pace_ok"),
                LimitLevel.NEAR: self._t("pace_fast"),
                LimitLevel.OVER: self._t("pace_over"),
                LimitLevel.NONE: self._t("pace"),
            }[pace.pace_level]
            body.append(self._kicker(self._t("pace")))
            if pace.expected_cents is not None:
                body.append(
                    ft.Text(
                        f"{self._t('expected_today')} {format_eur(pace.expected_cents)}, {pace_label}",
                        size=TYPE_CAPTION,
                        color=pace_color,
                    )
                )
            if pace.daily_allowance_cents is not None:
                body.append(
                    ft.Text(
                        f"{self._t('daily_allowance')} {format_eur(pace.daily_allowance_cents)}, "
                        f"{self._t('remaining_days')} {pace.remaining_days}",
                        size=TYPE_CAPTION,
                        color=self.p.text,
                    )
                )
        body.append(ft.Container(height=4))
        body.extend(rows)
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=SPACE_LG, vertical=SPACE_MD),
            border_radius=ft.BorderRadius.all(RADIUS_LG),
            bgcolor=self.p.surface,
            border=ft.Border.all(1, self.p.line),
            content=ft.Column(spacing=SPACE_SM, controls=body),
        )

    def _new_category_tile(self) -> ft.Container:
        return ft.Container(
            width=104,
            height=76,
            border_radius=ft.BorderRadius.all(18),
            bgcolor=self.p.surface,
            border=ft.Border.all(1, self.p.primary),
            alignment=ft.Alignment.CENTER,
            ink=True,
            tooltip=self._t("new_category_tooltip"),
            on_click=self._open_new_from_home,
            content=ft.Column(
                spacing=0,
                tight=True,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text("+", size=26, weight=ft.FontWeight.W_600, color=self.p.primary),
                    ft.Text(self._t("new"), size=12, weight=ft.FontWeight.W_600, color=self.p.primary),
                ],
            ),
        )

    def _category_tile(self, category: SpendingCategory) -> ft.Container:
        selected = category.id == self.selected_id
        accent = self.p.paint(category.color)
        return ft.Container(
            width=104,
            height=76,
            border_radius=ft.BorderRadius.all(18),
            bgcolor=ft.Colors.with_opacity(0.16, accent) if selected else self.p.surface,
            border=ft.Border.all(1.5 if selected else 1, accent if selected else self.p.line),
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
                        color=self.p.text if selected else self.p.muted,
                    ),
                ],
            ),
        )

    def _amount_chip(self, euros: int, accent: str) -> ft.Container:
        return ft.Container(
            width=100,
            height=52,
            border_radius=ft.BorderRadius.all(16),
            bgcolor=self.p.surface,
            border=ft.Border.all(1, self.p.line),
            alignment=ft.Alignment.CENTER,
            ink=True,
            on_click=self._bind_amount(euros),
            tooltip=format_eur(euros * 100),
            content=ft.Text(
                format_eur(euros * 100),
                size=16,
                weight=ft.FontWeight.W_700,
                color=self.p.text,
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
        color = self.p.paint(category.color) if category is not None else self.p.muted
        name = category.name if category is not None else self._t("round")
        emoji = category.emoji if category is not None else "•"
        zone = datetime.now().astimezone().tzinfo or timezone.utc
        created_day = expense.created_at.astimezone(zone).date()
        if created_day == expense.night_date:
            subtitle = format_clock(expense.created_at, tz=zone)
        else:
            subtitle = self._t("added_later")
        if expense.note:
            subtitle = f"{subtitle}, {expense.note}"

        async def _remove(_event: ft.Event[ft.IconButton], expense_id: str = expense.id) -> None:
            await self._delete(expense_id)

        async def _open(_event: ft.Event[ft.Container], expense_id: str = expense.id) -> None:
            if editable:
                await self._open_edit(expense_id)

        return ft.Container(
            border_radius=ft.BorderRadius.all(16),
            bgcolor=self.p.surface,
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
                                ft.Text(name, size=15, weight=ft.FontWeight.W_600, color=self.p.text),
                                ft.Text(
                                    subtitle,
                                    size=12,
                                    color=self.p.muted,
                                    max_lines=2,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                            ],
                        ),
                    ),
                    ft.Container(
                        width=8,
                        height=8,
                        bgcolor=color,
                        border_radius=ft.BorderRadius.all(8),
                    ),
                    ft.Text(format_eur(expense.amount_cents), size=TYPE_BODY, weight=ft.FontWeight.W_700, color=self.p.text),
                    ft.IconButton(
                        icon=ft.Icons.CLOSE,
                        icon_size=18,
                        icon_color=self.p.muted,
                        tooltip=self._t("remove_named", name=name),
                        on_click=_remove,
                    ),
                ],
            ),
        )

    def _category_admin_row(
        self,
        category: SpendingCategory,
        index: int,
        count: int,
        cents: int = 0,
        percent: int = 0,
    ) -> ft.Control:
        limit = category.month_limit_cents
        badge = None
        bar_color = self.p.paint(category.color)
        fraction = min(1.0, percent / 100) if percent else 0
        if limit:
            fraction = min(1.0, cents / limit) if limit else 0
            if cents >= limit:
                badge = self._t("over_limit")
                bar_color = self.p.negative
            elif cents * 10 >= limit * 8:
                badge = self._t("near_limit")
                bar_color = self.p.warning
        header = ft.Row(
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Text(category.emoji, size=20),
                ft.Text(category.name, expand=True, color=self.p.text, weight=ft.FontWeight.W_600),
                ft.Text(self._t("night_chip") if category.kind == NIGHT else self._t("daily_chip"), size=TYPE_CAPTION, color=self.p.muted),
                ft.Text(f"{percent}%", size=TYPE_CAPTION, weight=ft.FontWeight.W_700, color=self.p.text),
            ],
        )
        actions = ft.Row(
            alignment=ft.MainAxisAlignment.END,
            controls=[
                ft.IconButton(
                    icon=ft.Icons.KEYBOARD_ARROW_UP,
                    icon_color=self.p.muted if index == 0 else self.p.text,
                    on_click=self._move_category(category.id, -1),
                    tooltip=self._t("move_up"),
                ),
                ft.IconButton(
                    icon=ft.Icons.KEYBOARD_ARROW_DOWN,
                    icon_color=self.p.muted if index == count - 1 else self.p.text,
                    on_click=self._move_category(category.id, 1),
                    tooltip=self._t("move_down"),
                ),
                ft.IconButton(
                    icon=ft.Icons.EDIT,
                    icon_color=self.p.primary,
                    on_click=self._open_category(category),
                    tooltip=self._t("edit"),
                ),
                ft.IconButton(
                    icon=ft.Icons.DELETE_OUTLINE,
                    icon_color=self.p.negative,
                    on_click=self._remove_category(category.id),
                    tooltip=self._t("delete"),
                ),
            ],
        )
        detail_bits = [self._t("month_share", amount=format_eur(cents), percent=percent)]
        if badge:
            detail_bits.append(badge)
        if limit:
            detail_bits.append(self._t("spent_of_limit", spent=format_eur(cents), limit=format_eur(limit)))
        return ft.Container(
            bgcolor=self.p.surface,
            border_radius=ft.BorderRadius.all(16),
            border=ft.Border.all(1, self.p.line),
            padding=ft.Padding.symmetric(horizontal=10, vertical=8),
            content=ft.Column(
                spacing=6,
                controls=[
                    header,
                    actions,
                    ft.ProgressBar(value=fraction, color=bar_color, bgcolor=self.p.track, bar_height=8),
                    ft.Text(", ".join(detail_bits), size=TYPE_CAPTION, color=self.p.negative if badge == self._t("over_limit") else self.p.muted),
                ],
            ),
        )

    def _archived_row(self, category: SpendingCategory) -> ft.Control:
        return ft.Container(
            bgcolor=self.p.surface,
            border_radius=ft.BorderRadius.all(16),
            padding=ft.Padding.symmetric(horizontal=10, vertical=6),
            content=ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(category.emoji, size=20),
                    ft.Text(category.name, expand=True, color=self.p.muted),
                    self._text_button(self._t("restore"), self._restore_category(category.id)),
                ],
            ),
        )

    def _edit_category_chip(self, category: SpendingCategory) -> ft.Container:
        selected = category.id == self._edit_category_id
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=10, vertical=8),
            border_radius=ft.BorderRadius.all(16),
            bgcolor=ft.Colors.with_opacity(0.16, self.p.paint(category.color)) if selected else self.p.surface,
            border=ft.Border.all(1.5 if selected else 1, self.p.paint(category.color) if selected else self.p.line),
            ink=True,
            on_click=self._pick_edit_category(category.id),
            content=ft.Text(f"{category.emoji}  {category.name}", size=13, color=self.p.text),
        )

    def _swatch(self, color: str) -> ft.Container:
        stored = canonical_category_color(color)
        selected = stored == canonical_category_color(self._form_color)
        return ft.Container(
            width=36,
            height=36,
            bgcolor=self.p.paint(stored),
            border_radius=ft.BorderRadius.all(18),
            border=ft.Border.all(3 if selected else 0, self.p.text),
            ink=True,
            on_click=self._pick_color(stored),
        )

    def _choice_chip(self, label: str, *, selected: bool, on_click) -> ft.Container:
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=12, vertical=12),
            height=44,
            border_radius=ft.BorderRadius.all(16),
            bgcolor=ft.Colors.with_opacity(0.22, self.p.primary) if selected else self.p.surface,
            border=ft.Border.all(1.5 if selected else 1, self.p.primary if selected else self.p.line),
            ink=True,
            on_click=on_click,
            content=ft.Text(label, size=13, weight=ft.FontWeight.W_600, color=self.p.text),
        )

    def _empty_history(self) -> ft.Control:
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=8, vertical=28),
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
                controls=[
                    ft.Icon(icon=ft.Icons.NIGHTLIFE, size=36, color=self.p.primary),
                    ft.Text(self._t("nothing_logged"), size=18, weight=ft.FontWeight.W_700, color=self.p.text),
                    ft.Text(self._t("night_young"), size=13, color=self.p.muted),
                    ft.Text(self._t("history_empty_cta"), size=13, color=self.p.muted),
                    self._text_button(self._t("home"), self._back_home),
                ],
            ),
        )

    def _wordmark(self) -> ft.Control:
        return ft.Row(
            spacing=SPACE_SM,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                logo_image(22),
                ft.Text(
                    "Budget Animal",
                    style=ft.TextStyle(
                        size=18,
                        weight=ft.FontWeight.W_700,
                        color=self.p.text,
                        font_family=FONT_FAMILY,
                    ),
                ),
            ],
        )

    def _screen_title(self, title: str) -> ft.Control:
        return ft.Text(
            title,
            size=TYPE_TITLE,
            weight=ft.FontWeight.W_700,
            color=self.p.text,
        )

    def _store_caption(self) -> ft.Text:
        if self._is_web():
            return ft.Text(
                self._t("store_caption_web"),
                size=TYPE_CAPTION,
                color=self.p.muted,
            )
        path = self.store_path
        try:
            display = "~/" + path.relative_to(Path.home()).as_posix()
        except ValueError:
            display = str(path)
        return ft.Text(
            self._t("store_caption", path=display),
            size=TYPE_CAPTION,
            color=self.p.muted,
            selectable=True,
        )

    def _kicker(self, text: str) -> ft.Text:
        return ft.Text(
            text,
            style=ft.TextStyle(
                size=TYPE_SMALL,
                weight=ft.FontWeight.W_600,
                color=self.p.muted,
                font_family=FONT_FAMILY,
            ),
        )

    def _text_button(self, label: str, on_click) -> ft.TextButton:
        return ft.TextButton(
            content=ft.Text(label, size=TYPE_SMALL, weight=ft.FontWeight.W_600, color=self.p.link),
            on_click=on_click,
        )

    def _primary_button(self, label: str, on_click) -> ft.Control:
        return ft.Container(
            height=48,
            border_radius=ft.BorderRadius.all(16),
            bgcolor=self.p.primary,
            alignment=ft.Alignment.CENTER,
            ink=True,
            on_click=on_click,
            content=ft.Text(label, size=16, weight=ft.FontWeight.W_700, color=self.p.on_primary),
        )

    def _share_preview_image(self) -> ft.Control | None:
        path = self._share_preview
        if path is None or not path.is_file():
            return None
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        return ft.Image(src=f"data:image/png;base64,{encoded}", fit=ft.BoxFit.CONTAIN, width=280)

    def _track(self, name: str) -> None:
        record_event(self.store_path, name, enabled=self._analytics_on)

    def _set_analytics(self, enabled: bool):
        async def _on_click(_event: ft.Event[ft.Container]) -> None:
            save_ui_prefs(self.store_path, analytics="on" if enabled else "off")
            self._analytics_on = enabled
            if not enabled:
                clear_usage(self.store_path)
            await self._show_settings()
            self.page.update()

        return _on_click

    async def _copy_usage(self, _event: ft.Event[ft.Control] | None = None) -> None:
        summary = usage_summary(self.store_path)
        if not summary:
            self._toast(self._t("analytics_empty"))
            return
        if self._clipboard is not None:
            try:
                await self._clipboard.set(summary)
            except Exception:
                pass
        self._toast(self._t("analytics_copied"))

    async def _open_feedback(self, _event: ft.Event[ft.Control] | None = None) -> None:
        self._track("feedback_opened")
        if self._url_launcher is not None:
            try:
                await self._url_launcher.launch_url(FEEDBACK_URL)
                return
            except Exception:
                pass
        self._toast(FEEDBACK_URL)

    def _field(self, hint: str, **extra: object) -> ft.TextField:
        radius = ft.BorderRadius.all(16)
        return ft.TextField(
            hint_text=hint,
            filled=True,
            bgcolor=self.p.surface,
            color=self.p.text,
            cursor_color=self.p.primary,
            border={
                ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                    border_radius=radius,
                    side=ft.BorderSide(width=1, color=self.p.line),
                ),
                ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                    border_radius=radius,
                    side=ft.BorderSide(width=1.5, color=self.p.primary),
                ),
            },
            hint_style=ft.TextStyle(color=self.p.muted, size=15),
            text_style=ft.TextStyle(color=self.p.text, size=16, weight=ft.FontWeight.W_600),
            content_padding=ft.Padding.symmetric(horizontal=14, vertical=12),
            **extra,  # type: ignore[arg-type]
        )

    def _build_nav(self) -> ft.NavigationBar:
        return ft.NavigationBar(
            selected_index=0,
            bgcolor=self.p.nav,
            indicator_color=ft.Colors.with_opacity(0.35, self.p.primary),
            elevation=0,
            label_behavior=ft.NavigationBarLabelBehavior.ALWAYS_SHOW,
            destinations=[
                ft.NavigationBarDestination(icon=ft.Icons.HOME, label=self._t("home")),
                ft.NavigationBarDestination(icon=ft.Icons.SAVINGS, label=self._t("plans")),
                ft.NavigationBarDestination(icon=ft.Icons.CATEGORY, label=self._t("categories")),
                ft.NavigationBarDestination(icon=ft.Icons.RECEIPT_LONG, label=self._t("history")),
                ft.NavigationBarDestination(icon=ft.Icons.SETTINGS, label=self._t("settings")),
            ],
            on_change=self._on_nav,
        )

    def _toast(self, message: str, undo=None) -> None:
        self._hide_toast()

        async def _undo_click(_event: ft.Event[ft.Control]) -> None:
            self._hide_toast()
            self.page.update()
            if undo is not None:
                await undo()

        async def _dismiss() -> None:
            await asyncio.sleep(5)
            if self._toast_banner is banner:
                self._hide_toast()
                self.page.update()

        actions: list[ft.Control] = [
            ft.Text(message, size=14, color=self.p.text, expand=True),
        ]
        if undo is not None:
            actions.append(
                ft.TextButton(
                    content=ft.Text(
                        self._t("undo"),
                        size=14,
                        weight=ft.FontWeight.W_700,
                        color=self.p.link,
                    ),
                    on_click=_undo_click,
                )
            )
        banner = ft.Container(
            left=16,
            right=16,
            top=12,
            padding=ft.Padding.symmetric(horizontal=14, vertical=10),
            border_radius=ft.BorderRadius.all(16),
            bgcolor=self.p.raised,
            border=ft.Border.all(1, self.p.line),
            content=ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=actions,
            ),
        )
        self._toast_banner = banner
        self.page.overlay.append(banner)
        self.page.update()
        self.page.run_task(_dismiss)

    def _hide_toast(self) -> None:
        banner = self._toast_banner
        self._toast_banner = None
        if banner is not None and banner in self.page.overlay:
            self.page.overlay.remove(banner)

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

    def _t(self, key: str, **kwargs: object) -> str:
        return t(self._lang, key, **kwargs)

    def _set_theme(self, mode: str):
        async def _on_click(_event: ft.Event[ft.Container]) -> None:
            self._mode = resolve_mode(mode)
            self.p = palette_for(self._mode)
            save_ui_prefs(self.store_path, language=self._lang, theme=self._mode)
            self._apply_chrome()
            if self._nav is not None:
                selected = self._nav.selected_index
                self.page.navigation_bar = self._build_nav()
                self._nav = self.page.navigation_bar
                self._nav.selected_index = selected
            await self._refresh_current()
            self.page.update()

        return _on_click

    def _launch_blob(self) -> str:
        parts = [
            str(getattr(self.page, "route", "") or ""),
            str(getattr(self.page, "url", "") or ""),
            str(getattr(self.page, "query", "") or ""),
        ]
        return " ".join(parts).lower()

    def _launch_tab(self) -> int | None:
        blob = self._launch_blob()
        mapping = {
            "tab=home": 0,
            "tab=plans": 1,
            "tab=categories": 2,
            "tab=history": 3,
            "tab=settings": 4,
        }
        for needle, index in mapping.items():
            if needle in blob:
                return index
        return None

    def _read_browser_language(self) -> str:
        return detect_device_language(use_os=not bool(getattr(self.page, "web", False)))

    async def _detect_first_launch_language(self) -> str:
        tags: list[object] = []
        launch = self._launch_blob()
        if "lang=el" in launch or "locale=el" in launch:
            tags.append("el")
        elif "lang=en" in launch or "locale=en" in launch:
            tags.append("en")
        try:
            info = await self.page.get_device_info()
        except Exception:
            info = None
        locales = getattr(info, "locales", None) or []
        for item in locales:
            tags.append(getattr(item, "language_code", None) or str(item))
        return detect_device_language(*tags, use_os=not self._is_web())

    def _launch_theme(self) -> str | None:
        blob = self._launch_blob()
        if "theme=dark" in blob:
            return DARK
        if "theme=light" in blob:
            return LIGHT
        return None

    def _notice_banner(self, message: str) -> ft.Control:
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=12, vertical=10),
            border_radius=ft.BorderRadius.all(16),
            bgcolor=self.p.surface,
            border=ft.Border.all(1, self.p.warning),
            content=ft.Text(message, size=13, color=self.p.warning),
        )

    def _filter_history(self, expenses: list[Expense]) -> list[Expense]:
        return filter_history(
            expenses,
            self._categories,
            query=self._history_query,
            kind=self._history_kind,
            category_id=self._history_category,
            year=self._history_year,
            month=self._history_month,
        )

    def _history_chip_controls(self, expenses: list[Expense]) -> list[ft.Control]:
        chips: list[ft.Control] = [
            self._choice_chip(
                self._t("filter_all"),
                selected=self._history_kind == "all",
                on_click=self._set_history_kind("all"),
            ),
            self._choice_chip(
                self._t("filter_night"),
                selected=self._history_kind == NIGHT,
                on_click=self._set_history_kind(NIGHT),
            ),
            self._choice_chip(
                self._t("filter_daily"),
                selected=self._history_kind == DAILY,
                on_click=self._set_history_kind(DAILY),
            ),
            self._choice_chip(
                self._t("filter_month_all"),
                selected=self._history_year is None,
                on_click=self._set_history_month(None, None),
            ),
        ]
        for year, month in months_in_history(expenses):
            chips.append(
                self._choice_chip(
                    month_label(year, month, self._lang),
                    selected=self._history_year == year and self._history_month == month,
                    on_click=self._set_history_month(year, month),
                )
            )
        for category in self._categories.values():
            if category.archived:
                continue
            chips.append(
                self._choice_chip(
                    f"{category.emoji} {category.name}",
                    selected=self._history_category == category.id,
                    on_click=self._set_history_category(category.id),
                )
            )
        return chips

    async def _fill_history_results(self) -> None:
        if self._history_results is None or self._history_summary is None:
            return
        expenses = await self._ledger.expenses()
        home = await self._ledger.home()
        filtered = self._filter_history(expenses)
        total = history_total_cents(filtered)
        page, has_more = paginate_history(filtered, limit=self._history_limit)
        self._history_summary.value = (
            f"{rounds_label(len(filtered), self._lang)} · {self._t('history_total', amount=format_eur(total))}"
        )
        controls: list[ft.Control] = []
        if not expenses:
            controls.append(self._empty_history())
        elif not filtered:
            controls.append(ft.Text(self._t("no_matches"), size=14, color=self.p.muted))
        else:
            if has_more or self._history_limit > HISTORY_PAGE_SIZE:
                controls.append(
                    ft.Text(
                        self._t("showing_of", shown=len(page), total=len(filtered)),
                        size=12,
                        color=self.p.muted,
                    )
                )
            for night, items in group_by_night(page):
                spent = sum(item.amount_cents for item in items)
                controls.append(
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            self._kicker(night_heading(night, tonight=home.tonight, language=self._lang)),
                            ft.Text(format_eur(spent), size=13, weight=ft.FontWeight.W_700, color=self.p.text),
                        ],
                    )
                )
                controls.extend(self._expense_row(item, editable=True) for item in items)
            if has_more:
                controls.append(self._text_button(self._t("load_more"), self._load_more_history))
        self._history_results.controls = controls
        if self._history_chips is not None:
            self._history_chips.controls = self._history_chip_controls(expenses)

    def _on_history_search(self, event: ft.Event[ft.TextField]) -> None:
        self._history_query = event.control.value or ""
        self._history_limit = HISTORY_PAGE_SIZE

        async def _refresh() -> None:
            await self._fill_history_results()
            self.page.update()

        self.page.run_task(_refresh)

    def _set_history_kind(self, kind: str):
        async def _on_click(_event: ft.Event[ft.Container]) -> None:
            self._history_kind = kind
            if kind == "all":
                self._history_category = ""
            self._history_limit = HISTORY_PAGE_SIZE
            await self._fill_history_results()
            self.page.update()

        return _on_click

    def _set_history_category(self, category_id: str):
        async def _on_click(_event: ft.Event[ft.Container]) -> None:
            self._history_category = "" if self._history_category == category_id else category_id
            self._history_limit = HISTORY_PAGE_SIZE
            await self._fill_history_results()
            self.page.update()

        return _on_click

    def _set_history_month(self, year: int | None, month: int | None):
        async def _on_click(_event: ft.Event[ft.Container]) -> None:
            self._history_year = year
            self._history_month = month
            self._history_limit = HISTORY_PAGE_SIZE
            await self._fill_history_results()
            self.page.update()

        return _on_click

    async def _load_more_history(self, _event: ft.Event[ft.Control] | None = None) -> None:
        self._history_limit += HISTORY_PAGE_SIZE
        await self._fill_history_results()
        self.page.update()

    async def _goto_plans(self, _event: ft.Event[ft.Control] | None = None) -> None:
        await self._open_tab(1)
        self.page.update()

    def _set_encryption(self, enabled: bool):
        async def _on_click(_event: ft.Event[ft.Container]) -> None:
            self._show_busy()
            try:
                await self._patch_settings(encryption_enabled=enabled)
                await self._show_settings()
            finally:
                self._hide_busy()
            self.page.update()

        return _on_click

    def _show_pin_lock(self) -> None:
        remaining = self._pin.locked_remaining()
        self._pin_field = self._field(self._t("pin_hint"), password=True, can_reveal_password=True)
        if self._pin.damaged():
            message = self._t("pin_damaged")
        else:
            message = self._t("pin_locked", seconds=remaining) if remaining else self._t("enter_pin")
        self.page.navigation_bar = None
        self.page.controls.clear()
        self.page.add(
            ft.SafeArea(
                content=ft.Container(
                    padding=ft.Padding.all(24),
                    content=ft.Column(
                        spacing=14,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            self._wordmark(),
                            ft.Text(message, size=20, weight=ft.FontWeight.W_700, color=self.p.text),
                            self._pin_field,
                            self._text_button(self._t("unlock"), self._try_unlock),
                            self._text_button(self._t("forgot_pin"), self._show_forgot_pin),
                            ft.Text("", size=13, color=self.p.negative, key="pin-error"),
                        ],
                    ),
                )
            )
        )
        self.page.update()

    async def _try_unlock(self, _event: ft.Event[ft.Control] | None = None) -> None:
        pin = self._pin_field.value or ""
        if self._pin.damaged():
            self._toast(self._t("pin_damaged"))
            return
        remaining = self._pin.locked_remaining()
        if remaining:
            self._toast(self._t("pin_locked", seconds=remaining))
            return
        if self._pin.unlock(pin):
            self._unlocked = True
            self.page.controls.clear()
            self._show_startup_loader()
            await self._boot()
            self.page.update()
            return
        remaining = self._pin.locked_remaining()
        self._toast(self._t("pin_locked", seconds=remaining) if remaining else self._t("pin_wrong"))
        self._show_pin_lock()

    async def _open_pin_setup(self, _event: ft.Event[ft.Control] | None = None) -> None:
        self._screen = "pin-setup"
        self._pin_new = self._field(self._t("set_pin"), password=True, can_reveal_password=True)
        self._pin_confirm_field = self._field(self._t("confirm_pin"), password=True, can_reveal_password=True)
        rows: list[ft.Control] = [
            self._screen_title(self._t("pin_lock")),
            self._pin_new,
            self._pin_confirm_field,
        ]
        if self._pin.enabled():
            self._pin_current_field = self._field(self._t("current_pin"), password=True, can_reveal_password=True)
            rows.insert(2, self._pin_current_field)
        rows.extend(
            [
                self._text_button(self._t("save"), self._save_pin),
                self._text_button(self._t("back"), self._back_settings),
            ]
        )
        assert self._body is not None
        self._body.controls = rows
        self.page.update()

    async def _save_pin(self, _event: ft.Event[ft.Control] | None = None) -> None:
        new_pin = self._pin_new.value or ""
        confirm = self._pin_confirm_field.value or ""
        current = None
        if self._pin.enabled():
            current = getattr(self, "_pin_current_field", None)
            current = current.value if current is not None else ""
        if new_pin != confirm:
            self._toast(self._t("pin_wrong"))
            return
        try:
            self._pin.set_pin(new_pin, current=current)
        except PinError as exc:
            self._toast(str(exc))
            return
        self._toast(self._t("pin_saved"))
        await self._show_settings()
        self.page.update()

    async def _open_pin_disable(self, _event: ft.Event[ft.Control] | None = None) -> None:
        self._screen = "pin-disable"
        self._pin_current_field = self._field(self._t("current_pin"), password=True, can_reveal_password=True)
        assert self._body is not None
        self._body.controls = [
            self._screen_title(self._t("disable_pin")),
            self._pin_current_field,
            self._text_button(self._t("disable_pin"), self._disable_pin),
            self._text_button(self._t("back"), self._back_settings),
        ]
        self.page.update()

    async def _disable_pin(self, _event: ft.Event[ft.Control] | None = None) -> None:
        try:
            self._pin.disable(self._pin_current_field.value or "")
        except PinError as exc:
            self._toast(str(exc))
            return
        self._toast(self._t("pin_removed"))
        await self._show_settings()
        self.page.update()

    async def _withdraw_consent(self, _event: ft.Event[ft.Control] | None = None) -> None:
        try:
            await self._ledger.withdraw_counter_consent()
        except Exception:
            self._toast(self._t("couldnt_save"))
            return
        await self._show_settings()
        self.page.update()

    async def _export_data(self, _event: ft.Event[ft.Control] | None = None) -> None:
        self._show_busy()
        try:
            json_path, csv_path = await export_personal_data(self._ledger, self.store_path.parent / "exports")
        except Exception:
            self._hide_busy()
            self._toast(self._t("couldnt_export"))
            return
        self._hide_busy()
        self._toast(self._t("exported_to", folder=str(json_path.parent)))

    async def _open_wipe(self, _event: ft.Event[ft.Control] | None = None) -> None:
        self._screen = "wipe"
        self._wipe_field = self._field("DELETE / ΔΙΑΓΡΑΦΗ", value=self._wipe_draft)
        assert self._body is not None
        self._body.controls = [
            self._screen_title(self._t("delete_all")),
            ft.Text(self._t("delete_confirm_help"), size=14, color=self.p.muted),
            self._wipe_field,
            self._text_button(self._t("erase"), self._confirm_wipe),
            self._text_button(self._t("cancel"), self._back_settings),
        ]
        self.page.update()

    async def _confirm_wipe(self, _event: ft.Event[ft.Control] | None = None) -> None:
        typed = self._wipe_field.value or ""
        self._show_busy()
        try:
            await erase_all_data(self._ledger, typed)
        except ExpenseError as exc:
            self._hide_busy()
            self._toast(str(exc))
            return
        self._hide_busy()
        self._wipe_draft = ""
        prefs = load_ui_prefs(self.store_path)
        self._lang = prefs["language"]
        self._mode = prefs["theme"]
        self.p = palette_for(self._mode)
        self._apply_chrome()
        self._toast(self._t("erased"))
        await self._show_home()
        self.page.update()

    async def _open_restore(self, _event: ft.Event[ft.Control] | None = None) -> None:
        self._screen = "restore"
        self._restore_ready = False
        self._restore_field = self._field(self._t("restore_path"), value=self._restore_draft)
        assert self._body is not None
        self._body.controls = [
            self._screen_title(self._t("restore_backup")),
            ft.Text(self._t("restore_help"), size=14, color=self.p.muted),
            self._restore_field,
            self._text_button(self._t("pick_backup"), self._pick_backup),
            self._text_button(self._t("restore_now"), self._prepare_restore),
            self._text_button(self._t("back"), self._back_settings),
        ]
        self.page.update()

    async def _pick_backup(self, _event: ft.Event[ft.Control] | None = None) -> None:
        if self._file_picker is None:
            return
        try:
            files = await self._file_picker.pick_files(
                allow_multiple=False,
                allowed_extensions=["json"],
                with_data=True,
            )
        except Exception:
            self._toast(self._t("restore_invalid"))
            return
        if not files:
            return
        picked = files[0]
        if picked.path:
            self._restore_draft = picked.path
            if getattr(self, "_restore_field", None) is not None:
                self._restore_field.value = picked.path
        elif picked.bytes:
            self._restore_bytes = picked.bytes
            self._restore_draft = picked.name
            if getattr(self, "_restore_field", None) is not None:
                self._restore_field.value = picked.name
        self.page.update()

    async def _prepare_restore(self, _event: ft.Event[ft.Control] | None = None) -> None:
        raw_path = (self._restore_field.value if getattr(self, "_restore_field", None) is not None else "") or ""
        self._restore_draft = raw_path
        self._show_busy()
        try:
            path = Path(raw_path) if raw_path else None
            if path is not None and path.exists():
                from budget_animal.restore import parse_backup_file

                parse_backup_file(path)
            elif self._restore_bytes:
                from budget_animal.restore import parse_backup_bytes

                parse_backup_bytes(self._restore_bytes)
            else:
                raise RestoreError("missing")
        except (RestoreError, OSError):
            self._hide_busy()
            self._toast(self._t("restore_invalid"))
            return
        self._hide_busy()
        self._restore_ready = True
        assert self._body is not None
        self._body.controls = [
            self._screen_title(self._t("restore_backup")),
            ft.Text(self._t("restore_confirm"), size=14, color=self.p.text),
            self._text_button(self._t("restore_now"), self._confirm_restore),
            self._text_button(self._t("cancel"), self._open_restore),
        ]
        self.page.update()

    async def _confirm_restore(self, _event: ft.Event[ft.Control] | None = None) -> None:
        if not self._restore_ready:
            return
        self._show_busy()
        try:
            path = Path(self._restore_draft) if self._restore_draft else None
            if path is not None and path.exists():
                await restore_personal_data(self._ledger, path)
            elif self._restore_bytes:
                await restore_personal_data(self._ledger, self._restore_bytes)
            else:
                raise RestoreError("missing")
        except (RestoreError, RepositoryError, OSError):
            self._hide_busy()
            self._toast(self._t("restore_invalid"))
            return
        self._hide_busy()
        self._restore_bytes = None
        self._restore_ready = False
        self._toast(self._t("restored"))
        await self._show_settings()
        self.page.update()

    async def _open_recurring(self, _event: ft.Event[ft.Control] | None = None) -> None:
        self._screen = "recurring"
        items = await self._ledger.list_recurring()
        categories = [category for category in await self._remember_categories() if not category.archived]
        if categories and self._recurring_category not in {category.id for category in categories}:
            self._recurring_category = categories[0].id
        self._recurring_name_field = self._field(self._t("name"), value=self._recurring_name)
        self._recurring_amount_field = self._field(self._t("amount"), value=self._recurring_amount)
        rows: list[ft.Control] = [
            self._screen_title(self._t("recurring")),
            ft.Text(self._t("recurring_help"), size=13, color=self.p.muted),
        ]
        if not items:
            rows.append(ft.Text(self._t("no_recurring"), size=13, color=self.p.muted))
        today = date.today()
        key = month_key(today.year, today.month)
        for item in items:
            logged = item.last_logged_month == key
            rows.append(
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(f"{item.name}  {format_eur(item.amount_cents)}", expand=True, color=self.p.text),
                        self._text_button(
                            self._t("logged_month") if logged else self._t("log_month"),
                            None if logged else self._log_recurring_from_settings(item.id),
                        ),
                        self._text_button(self._t("remove"), self._remove_recurring(item.id)),
                    ],
                )
            )
        rows.extend(
            [
                self._kicker(self._t("add_recurring")),
                self._recurring_name_field,
                self._recurring_amount_field,
                ft.Row(
                    wrap=True,
                    spacing=8,
                    run_spacing=8,
                    controls=[
                        self._choice_chip(
                            f"{category.emoji} {category.name}",
                            selected=self._recurring_category == category.id,
                            on_click=self._set_recurring_category(category.id),
                        )
                        for category in categories
                    ],
                ),
                self._text_button(self._t("save"), self._save_recurring),
                self._text_button(self._t("back"), self._back_settings),
            ]
        )
        assert self._body is not None
        self._body.controls = rows
        self.page.update()

    def _set_recurring_category(self, category_id: str):
        async def _on_click(_event: ft.Event[ft.Container]) -> None:
            self._recurring_name = self._recurring_name_field.value or ""
            self._recurring_amount = self._recurring_amount_field.value or ""
            self._recurring_category = category_id
            await self._open_recurring()

        return _on_click

    async def _save_recurring(self, _event: ft.Event[ft.Control] | None = None) -> None:
        name = self._recurring_name_field.value or ""
        raw = self._recurring_amount_field.value or ""
        try:
            await self._ledger.add_recurring(
                name=name,
                amount_cents=parse_amount_to_cents(raw),
                category_id=self._recurring_category,
            )
        except ExpenseError as exc:
            self._toast(str(exc))
            return
        except RepositoryError:
            self._toast(self._t("couldnt_save"))
            return
        self._recurring_name = ""
        self._recurring_amount = ""
        self._toast(self._t("recurring_saved"))
        await self._open_recurring()

    def _remove_recurring(self, recurring_id: str):
        async def _on_click(_event: ft.Event[ft.Control] | None = None) -> None:
            try:
                await self._ledger.remove_recurring(recurring_id)
            except RepositoryError:
                self._toast(self._t("couldnt_remove"))
                return
            await self._open_recurring()

        return _on_click

    def _log_recurring_from_settings(self, recurring_id: str):
        async def _on_click(_event: ft.Event[ft.Control] | None = None) -> None:
            try:
                await self._ledger.log_recurring(recurring_id)
            except ExpenseError as exc:
                self._toast(str(exc))
                return
            except RepositoryError:
                self._toast(self._t("couldnt_save_unchanged"))
                return
            await self._open_recurring()

        return _on_click

    async def _show_privacy(self, _event: ft.Event[ft.Control] | None = None) -> None:
        self._screen = "privacy"
        policy = plain_doc(_privacy_text(self._lang))
        assert self._body is not None
        self._body.controls = [
            self._screen_title(self._t("privacy_policy")),
            ft.Text(policy, size=13, color=self.p.text, selectable=True),
            self._text_button(self._t("back"), self._back_settings),
        ]
        self.page.update()

    def _add_expense_button(self) -> ft.Control:
        return ft.Container(
            height=48,
            border_radius=ft.BorderRadius.all(16),
            bgcolor=self.p.primary,
            alignment=ft.Alignment.CENTER,
            ink=True,
            on_click=self._focus_add_expense,
            content=ft.Text(self._t("add_expense"), size=16, weight=ft.FontWeight.W_700, color=self.p.on_primary),
        )

    async def _focus_add_expense(self, _event: ft.Event[ft.Control] | None = None) -> None:
        if self._amount_field is not None:
            self._amount_field.focus()
            self.page.update()

    async def _show_onboarding(self) -> None:
        self._screen = "onboarding"
        self._onboarding_step = clamp_onboarding_step(self._onboarding_step)
        if self._body is None:
            self._body = self._new_body()
        else:
            self._fresh_body()
        if self._onboarding_step == ONBOARDING_LANGUAGE:
            self._body.controls = [
                self._wordmark(),
                ft.Text(self._t("onboarding_welcome"), size=26, weight=ft.FontWeight.W_700, color=self.p.text),
                ft.Text(self._t("onboarding_step1"), size=15, color=self.p.text),
                self._kicker(self._t("onboarding_language")),
                ft.Text(self._t("onboarding_language_help"), size=13, color=self.p.muted),
                ft.Row(
                    spacing=8,
                    controls=[
                        self._choice_chip("English", selected=self._lang != "el", on_click=self._set_language("en")),
                        self._choice_chip("Ελληνικά", selected=self._lang == "el", on_click=self._set_language("el")),
                    ],
                ),
                ft.Text(self._t("responsible_use"), size=13, color=self.p.warning),
                self._primary_button(self._t("continue"), self._onboarding_next),
                self._text_button(self._t("skip"), self._onboarding_skip),
            ]
        elif self._onboarding_step == ONBOARDING_LIMITS:
            month_default = _amount_text(DEFAULT_MONTH_LIMIT_CENTS)
            night_default = _amount_text(DEFAULT_NIGHT_LIMIT_CENTS)
            self._onboard_month_field = self._field(
                self._t("month_limit_euros"),
                value=self._onboard_month or month_default,
                label=self._t("month_limit"),
            )
            self._onboard_night_field = self._field(
                self._t("night_limit_euros"),
                value=self._onboard_night or night_default,
                label=self._t("night_limit"),
            )
            self._body.controls = [
                self._wordmark(),
                ft.Text(self._t("onboarding_limits"), size=26, weight=ft.FontWeight.W_700, color=self.p.text),
                ft.Text(self._t("onboarding_step2"), size=15, color=self.p.text),
                ft.Text(self._t("onboarding_month_help"), size=13, color=self.p.muted),
                self._onboard_month_field,
                self._text_button(self._t("skip_month"), self._onboarding_skip_month),
                ft.Text(self._t("onboarding_night_help"), size=13, color=self.p.muted),
                self._onboard_night_field,
                self._text_button(self._t("skip_night"), self._onboarding_skip_night),
                self._primary_button(self._t("continue"), self._onboarding_save_limits),
                self._text_button(self._t("skip"), self._onboarding_skip_limits),
            ]
        else:
            categories = await self._remember_categories()
            active = [category for category in categories if not category.archived]
            if active and self.selected_id not in {category.id for category in active}:
                self.selected_id = active[0].id
            selected = next((category for category in active if category.id == self.selected_id), None)
            accent = self.p.paint(selected.color) if selected is not None else self.p.primary
            self._sync_entry_date(selected.kind if selected is not None else NIGHT)
            self._amount_field = None
            self._note_field = None
            tiles = [self._category_tile(category) for category in active]
            self._body.controls = [
                self._wordmark(),
                ft.Text(self._t("onboarding_first"), size=26, weight=ft.FontWeight.W_700, color=self.p.text),
                ft.Text(self._t("onboarding_first_help"), size=15, color=self.p.text),
                ft.Text(self._t("tap_amount"), size=13, color=self.p.muted),
                ft.Row(
                    wrap=True,
                    spacing=8,
                    run_spacing=8,
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=tiles,
                ),
                ft.Row(
                    wrap=True,
                    spacing=8,
                    run_spacing=8,
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[self._amount_chip(euros, accent) for euros in QUICK_AMOUNT_EUROS],
                ),
                self._date_chip(selected.kind if selected is not None else NIGHT),
                self._text_button(self._t("skip_first"), self._onboarding_skip_first),
            ]
        self.page.update()

    async def _onboarding_next(self, _event: ft.Event[ft.Control] | None = None) -> None:
        self._onboarding_step = ONBOARDING_LIMITS
        await self._show_onboarding()

    async def _onboarding_skip(self, _event: ft.Event[ft.Control] | None = None) -> None:
        await self._complete_onboarding(apply_defaults=True)

    async def _onboarding_skip_month(self, _event: ft.Event[ft.Control] | None = None) -> None:
        self._onboard_month = ""
        if getattr(self, "_onboard_month_field", None) is not None:
            self._onboard_month_field.value = ""
        self.page.update()

    async def _onboarding_skip_night(self, _event: ft.Event[ft.Control] | None = None) -> None:
        self._onboard_night = ""
        if getattr(self, "_onboard_night_field", None) is not None:
            self._onboard_night_field.value = ""
        self.page.update()

    async def _onboarding_skip_limits(self, _event: ft.Event[ft.Control] | None = None) -> None:
        current = await self._ledger.settings()
        await self._ledger.save_settings(
            replace(current, month_limit_cents=None, night_limit_cents=None)
        )
        self._onboarding_step = ONBOARDING_FIRST_EXPENSE
        await self._show_onboarding()

    async def _onboarding_save_limits(self, _event: ft.Event[ft.Control] | None = None) -> None:
        month_raw = getattr(self, "_onboard_month_field", None)
        night_raw = getattr(self, "_onboard_night_field", None)
        try:
            month = parse_limit_to_cents((month_raw.value or "").strip()) if month_raw is not None else None
            night = parse_limit_to_cents((night_raw.value or "").strip()) if night_raw is not None else None
        except ExpenseError as exc:
            self._toast(str(exc))
            return
        current = await self._ledger.settings()
        await self._ledger.save_settings(
            replace(current, month_limit_cents=month, night_limit_cents=night)
        )
        self._onboarding_step = ONBOARDING_FIRST_EXPENSE
        await self._show_onboarding()

    async def _onboarding_skip_first(self, _event: ft.Event[ft.Control] | None = None) -> None:
        await self._complete_onboarding(apply_defaults=False)

    async def _onboarding_finish(self, _event: ft.Event[ft.Control] | None = None) -> None:
        await self._onboarding_save_limits()

    async def _complete_onboarding(self, *, apply_defaults: bool) -> None:
        current = await self._ledger.settings()
        changes: dict[str, object] = {"onboarding_completed": True}
        if apply_defaults:
            if current.month_limit_cents is None:
                changes["month_limit_cents"] = DEFAULT_MONTH_LIMIT_CENTS
            if current.night_limit_cents is None:
                changes["night_limit_cents"] = DEFAULT_NIGHT_LIMIT_CENTS
        await self._ledger.save_settings(replace(current, **changes))
        self._track("onboarding_done")
        await self._enter_home_after_onboarding()

    async def _enter_home_after_onboarding(self) -> None:
        self._nav = self._build_nav()
        self.page.navigation_bar = self._nav
        await self._show_home()
        self.page.update()

    async def _replay_onboarding(self, _event: ft.Event[ft.Control] | None = None) -> None:
        self._onboarding_step = ONBOARDING_LANGUAGE
        self.page.navigation_bar = None
        self._nav = None
        await self._show_onboarding()

    async def _show_forgot_pin(self, _event: ft.Event[ft.Control] | None = None) -> None:
        self._pin_recovery = True
        self._wipe_field = self._field("DELETE / ΔΙΑΓΡΑΦΗ")
        self.page.controls.clear()
        self.page.add(
            ft.SafeArea(
                content=ft.Container(
                    padding=ft.Padding.all(24),
                    content=ft.Column(
                        spacing=14,
                        controls=[
                            self._wordmark(),
                            ft.Text(self._t("forgot_pin"), size=22, weight=ft.FontWeight.W_700, color=self.p.text),
                            ft.Text(self._t("forgot_pin_help"), size=14, color=self.p.muted),
                            self._wipe_field,
                            self._text_button(self._t("erase"), self._confirm_pin_wipe),
                            self._text_button(self._t("back"), self._back_to_pin_lock),
                        ],
                    ),
                )
            )
        )
        self.page.update()

    async def _back_to_pin_lock(self, _event: ft.Event[ft.Control] | None = None) -> None:
        self._pin_recovery = False
        self._show_pin_lock()

    async def _confirm_pin_wipe(self, _event: ft.Event[ft.Control] | None = None) -> None:
        typed = self._wipe_field.value or ""
        try:
            await erase_all_data(self._ledger, typed)
        except ExpenseError as exc:
            self._toast(str(exc))
            return
        self._pin.clear()
        self._unlocked = True
        self._pin_recovery = False
        self.page.controls.clear()
        self._show_startup_loader()
        await self._boot()
        self.page.update()

    async def _show_terms(self, _event: ft.Event[ft.Control] | None = None) -> None:
        await self._show_legal("terms", "TERMS_OF_USE.md")

    async def _show_support(self, _event: ft.Event[ft.Control] | None = None) -> None:
        await self._show_legal("support", "SUPPORT.md")

    async def _show_legal(self, title_key: str, filename: str) -> None:
        self._screen = title_key
        text = plain_doc(_doc_text(filename, self._lang))
        assert self._body is not None
        self._body.controls = [
            self._screen_title(self._t(title_key)),
            ft.Text(text, size=13, color=self.p.text, selectable=True),
            self._text_button(self._t("back"), self._back_settings),
        ]
        self.page.update()


def _doc_text(filename: str, language: str) -> str:
    path = Path(__file__).resolve().parent.parent / "docs" / filename
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return t(language, "doc_missing")
    if language == "el" and "## Ελληνικά" in text:
        return text.split("## Ελληνικά", 1)[1].strip()
    if "## English" in text:
        english = text.split("## English", 1)[1]
        return english.split("## Ελληνικά", 1)[0].strip()
    return text


def _privacy_text(language: str) -> str:
    path = Path(__file__).resolve().parent.parent / "docs" / "PRIVACY_POLICY.md"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return t(language, "privacy_fallback")
    if language == "el" and "## Ελληνικά" in text:
        return text.split("## Ελληνικά", 1)[1].strip()
    if "## English" in text:
        english = text.split("## English", 1)[1]
        return english.split("## Ελληνικά", 1)[0].strip()
    return text


def _amount_text(cents: int) -> str:
    euros, remainder = divmod(cents, 100)
    if remainder == 0:
        return str(euros)
    return f"{euros}.{remainder:02d}"


async def main(page: ft.Page) -> None:
    await BudgetAnimalApp(page).mount()
