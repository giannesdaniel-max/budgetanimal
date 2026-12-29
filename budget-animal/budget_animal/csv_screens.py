"""Settings screens for CSV expense export and bank-statement import.

The rest of the app only opens these screens. Mapping, preview, and rules
stay in this module so Home, History, and share cards are left alone.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path

import flet as ft

from budget_animal.csv_import import (
    ColumnMapping,
    CsvImportError,
    DetectedCsv,
    PreviewRow,
    apply_mapping,
    build_preview,
    commit_preview,
    read_csv_bytes,
    read_csv_file,
)
from budget_animal.csv_rules import load_rules, new_rule, save_rules
from budget_animal.export import write_expenses_csv
from budget_animal.kinds import NIGHT
from budget_animal.models import SpendingCategory

_PREVIEW_LIMIT = 40
_NONE = ""


async def export_expenses_csv(app) -> None:
    app._show_busy()
    try:
        payload = await app._ledger.export_payload()
        csv_path = write_expenses_csv(app.store_path.parent / "exports", payload)
    except Exception:
        app._hide_busy()
        app._toast(app._t("couldnt_export"))
        return
    app._hide_busy()
    app._toast(app._t("exported_csv_to", folder=str(csv_path.parent)))


async def open_import(app, _event: ft.Event[ft.Control] | None = None) -> None:
    _ensure_state(app)
    app._screen = "csv-import"
    app._csv_step = "pick"
    await render_import(app)


async def render_import(app) -> None:
    _ensure_state(app)
    app._screen = "csv-import"
    if app._csv_step == "map" and app._csv_detected is not None:
        _render_map(app)
    elif app._csv_step == "preview" and app._csv_detected is not None:
        await _render_preview(app)
    else:
        _render_pick(app)
    app.page.update()


def _ensure_state(app) -> None:
    if getattr(app, "_csv_ready", False):
        return
    app._csv_ready = True
    app._csv_step = "pick"
    app._csv_path = ""
    app._csv_bytes: bytes | None = None
    app._csv_detected: DetectedCsv | None = None
    app._csv_mapping: ColumnMapping | None = None
    app._csv_rows: list[PreviewRow] = []
    app._csv_night_marks: dict[int, bool] = {}
    app._csv_category_overrides: dict[int, str] = {}
    app._csv_skip_overrides: dict[int, bool] = {}
    app._csv_rule_keyword = ""
    app._csv_rule_category = "food"
    app._csv_path_field = None
    app._csv_rule_field = None
    app._csv_map_fields: dict[str, ft.Dropdown] = {}


def _render_pick(app) -> None:
    app._csv_path_field = app._field(app._t("csv_path"), value=app._csv_path)
    assert app._body is not None
    app._body.controls = [
        app._screen_title(app._t("import_csv")),
        ft.Text(app._t("import_csv_help"), size=14, color=app.p.muted),
        app._csv_path_field,
        app._text_button(app._t("pick_csv"), app._pick_csv),
        app._text_button(app._t("csv_continue"), app._csv_load_file),
        app._text_button(app._t("back"), app._back_settings),
    ]


def _render_map(app) -> None:
    detected: DetectedCsv = app._csv_detected
    mapping = app._csv_mapping or detected.mapping
    headers = detected.headers
    app._csv_map_fields = {
        "date": _column_dropdown(app, app._t("csv_col_date"), headers, mapping.date),
        "description": _column_dropdown(app, app._t("csv_col_description"), headers, mapping.description),
        "amount": _column_dropdown(app, app._t("csv_col_amount"), headers, mapping.amount),
        "category": _column_dropdown(app, app._t("csv_col_category"), headers, mapping.category, optional=True),
        "debit": _column_dropdown(app, app._t("csv_col_debit"), headers, mapping.debit, optional=True),
        "credit": _column_dropdown(app, app._t("csv_col_credit"), headers, mapping.credit, optional=True),
    }
    delim = {",": "comma", ";": "semicolon", "\t": "tab", "|": "pipe"}.get(detected.delimiter, detected.delimiter)
    detected_line = app._t(
        "csv_detected",
        delimiter=delim,
        encoding=detected.encoding,
        decimal=app._t("csv_decimal_comma") if detected.decimal_comma else app._t("csv_decimal_dot"),
        dates=detected.date_order.upper(),
    )
    sample = detected.rows[0] if detected.rows else ()
    sample_bits = []
    for index, header in enumerate(headers[:6]):
        value = sample[index] if index < len(sample) else ""
        sample_bits.append(f"{header}: {value}")
    assert app._body is not None
    app._body.controls = [
        app._screen_title(app._t("csv_map_title")),
        ft.Text(app._t("csv_map_help"), size=14, color=app.p.muted),
        ft.Text(detected_line, size=13, color=app.p.text),
        ft.Text(" · ".join(sample_bits), size=12, color=app.p.muted),
        *app._csv_map_fields.values(),
        app._text_button(app._t("csv_preview"), app._csv_show_preview),
        app._text_button(app._t("back"), app._csv_back_pick),
    ]


async def _render_preview(app) -> None:
    categories = [category for category in await app._ledger.categories() if not category.archived]
    names = {category.id: category for category in categories}
    rows: list[PreviewRow] = app._csv_rows
    ready = [row for row in rows if row.importable]
    duplicates = sum(1 for row in rows if row.duplicate)
    skipped = sum(1 for row in rows if row.skip and not row.duplicate)
    rules = load_rules(app.store_path)
    app._csv_rule_field = app._field(app._t("csv_rule_keyword"), value=app._csv_rule_keyword)
    rule_category = app._csv_rule_category if app._csv_rule_category in names else (categories[0].id if categories else "other")
    app._csv_rule_category = rule_category
    controls: list[ft.Control] = [
        app._screen_title(app._t("csv_preview_title")),
        ft.Text(app._t("csv_preview_help"), size=14, color=app.p.muted),
        ft.Text(
            app._t(
                "csv_preview_counts",
                ready=len(ready),
                duplicates=duplicates,
                skipped=skipped,
                dup_word=app._t("csv_dup_one") if duplicates == 1 else app._t("csv_dup_many"),
            ),
            size=14,
            color=app.p.text,
        ),
        app._kicker(app._t("csv_rules")),
        ft.Text(app._t("csv_rules_help"), size=13, color=app.p.muted),
    ]
    for rule in rules[:8]:
        category = names.get(rule.category_id)
        label = f"{rule.keyword} → {category.name if category else rule.category_id}"
        controls.append(
            ft.Row(
                spacing=8,
                controls=[
                    ft.Text(label, size=13, color=app.p.text, expand=True),
                    app._text_button(app._t("remove"), app._csv_remove_rule(rule.keyword)),
                ],
            )
        )
    controls.extend(
        [
            app._csv_rule_field,
            _category_dropdown(app, categories, rule_category, app._csv_pick_rule_category),
            app._text_button(app._t("csv_add_rule"), app._csv_add_rule),
            app._kicker(app._t("csv_rows")),
        ]
    )
    shown = rows[:_PREVIEW_LIMIT]
    if not shown:
        controls.append(ft.Text(app._t("csv_no_rows"), size=13, color=app.p.muted))
    for row in shown:
        controls.append(_preview_card(app, row, categories, names))
    if len(rows) > _PREVIEW_LIMIT:
        controls.append(
            ft.Text(app._t("csv_more_rows", shown=_PREVIEW_LIMIT, total=len(rows)), size=12, color=app.p.muted)
        )
    controls.extend(
        [
            app._text_button(app._t("csv_import_now"), app._csv_commit),
            app._text_button(app._t("back"), app._csv_back_map),
        ]
    )
    assert app._body is not None
    app._body.controls = controls


def _preview_card(app, row: PreviewRow, categories: list[SpendingCategory], names: dict[str, SpendingCategory]) -> ft.Control:
    category = names.get(row.category_id)
    amount = _preview_amount(row.amount_cents)
    when = row.night_date.isoformat() if row.night_date else row.raw_date
    status = ""
    if row.duplicate:
        status = app._t("csv_duplicate")
    elif row.error:
        status = row.error
    elif row.skip_reason == "income":
        status = app._t("csv_income")
    elif row.skip_reason == "future":
        status = app._t("csv_future")
    elif row.skip:
        status = app._t("csv_skipped")
    night_label = app._t("csv_mark_night") if not row.mark_as_night else app._t("csv_marked_night")
    chips = [
        app._choice_chip(
            night_label,
            selected=row.mark_as_night,
            on_click=app._csv_toggle_night(row.index),
        ),
        app._choice_chip(
            app._t("csv_include_row") if row.skip else app._t("csv_skip_row"),
            selected=False,
            on_click=app._csv_toggle_skip(row.index),
        ),
    ]
    return ft.Container(
        padding=12,
        border_radius=ft.BorderRadius.all(16),
        bgcolor=app.p.surface,
        border=ft.Border.all(1, app.p.line),
        content=ft.Column(
            spacing=6,
            controls=[
                ft.Text(f"{when}  {amount}", size=14, weight=ft.FontWeight.W_700, color=app.p.text),
                ft.Text(row.description or app._t("csv_no_description"), size=13, color=app.p.text),
                ft.Text(
                    f"{category.emoji + ' ' if category else ''}{category.name if category else row.category_id}"
                    + (f" · {status}" if status else ""),
                    size=12,
                    color=app.p.muted,
                ),
                _category_dropdown(app, categories, row.category_id, app._csv_pick_row_category(row.index)),
                ft.Row(wrap=True, spacing=8, run_spacing=8, controls=chips),
                *(
                    [ft.Text(app._t("csv_night_hint"), size=12, color=app.p.warning)]
                    if row.suggested_night and not row.mark_as_night
                    else []
                ),
            ],
        ),
    )


def _preview_amount(cents: int | None) -> str:
    if cents is None:
        return "—"
    euros, remainder = divmod(abs(cents), 100)
    sign = "-" if cents < 0 else ""
    return f"{sign}€{euros}.{remainder:02d}"


def _column_dropdown(app, label: str, headers: tuple[str, ...], selected: int | None, *, optional: bool = False) -> ft.Dropdown:
    options = []
    if optional:
        options.append(ft.DropdownOption(key=_NONE, text=app._t("csv_col_none")))
    for index, header in enumerate(headers):
        options.append(ft.DropdownOption(key=str(index), text=header))
    value = _NONE if selected is None else str(selected)
    return ft.Dropdown(
        label=label,
        value=value,
        options=options,
        filled=True,
        fill_color=app.p.surface,
        color=app.p.text,
    )


def _category_dropdown(app, categories: list[SpendingCategory], selected: str, on_select) -> ft.Dropdown:
    options = [
        ft.DropdownOption(key=category.id, text=f"{category.emoji} {category.name}")
        for category in categories
    ]
    value = selected if any(category.id == selected for category in categories) else (categories[0].id if categories else None)
    return ft.Dropdown(
        label=app._t("csv_col_category"),
        value=value,
        options=options,
        filled=True,
        fill_color=app.p.surface,
        color=app.p.text,
        on_select=on_select,
    )


def _mapping_from_fields(app) -> ColumnMapping:
    fields = app._csv_map_fields

    def index_of(name: str) -> int | None:
        raw = fields[name].value if name in fields else None
        if raw in {None, _NONE}:
            return None
        try:
            return int(raw)
        except (TypeError, ValueError):
            return None

    amount = index_of("amount")
    detected: DetectedCsv = app._csv_detected
    amount_is_cents = False
    if amount is not None and amount < len(detected.headers):
        header = detected.headers[amount].casefold().replace(" ", "_")
        amount_is_cents = header in {"amount_cents", "cents"}
    return ColumnMapping(
        date=index_of("date"),
        description=index_of("description"),
        amount=amount,
        category=index_of("category"),
        debit=index_of("debit"),
        credit=index_of("credit"),
        amount_is_cents=amount_is_cents,
    )


async def pick_csv(app, _event: ft.Event[ft.Control] | None = None) -> None:
    if app._file_picker is None:
        return
    try:
        files = await app._file_picker.pick_files(
            allow_multiple=False,
            allowed_extensions=["csv", "txt"],
            with_data=True,
        )
    except Exception:
        app._toast(app._t("csv_invalid"))
        return
    if not files:
        return
    picked = files[0]
    if picked.path:
        app._csv_path = picked.path
        app._csv_bytes = None
        if app._csv_path_field is not None:
            app._csv_path_field.value = picked.path
    elif picked.bytes:
        app._csv_bytes = picked.bytes
        app._csv_path = picked.name
        if app._csv_path_field is not None:
            app._csv_path_field.value = picked.name
    app.page.update()


async def load_file(app, _event: ft.Event[ft.Control] | None = None) -> None:
    raw_path = (app._csv_path_field.value if app._csv_path_field is not None else "") or app._csv_path
    app._csv_path = raw_path
    app._show_busy()
    try:
        path = Path(raw_path) if raw_path else None
        if path is not None and path.exists():
            detected = read_csv_file(path)
        elif app._csv_bytes:
            detected = read_csv_bytes(app._csv_bytes)
        else:
            raise CsvImportError("missing")
    except (CsvImportError, OSError):
        app._hide_busy()
        app._toast(app._t("csv_invalid"))
        return
    app._hide_busy()
    app._csv_detected = detected
    app._csv_mapping = detected.mapping
    app._csv_night_marks = {}
    app._csv_category_overrides = {}
    app._csv_skip_overrides = {}
    app._csv_step = "map"
    await render_import(app)


async def show_preview(app, _event: ft.Event[ft.Control] | None = None) -> None:
    if app._csv_detected is None:
        return
    mapping = _mapping_from_fields(app)
    if not mapping.ready():
        app._toast(app._t("csv_need_columns"))
        return
    detected = apply_mapping(app._csv_detected, mapping)
    app._csv_detected = detected
    app._csv_mapping = mapping
    await _rebuild_preview(app)
    app._csv_step = "preview"
    await render_import(app)


async def commit_import(app, _event: ft.Event[ft.Control] | None = None) -> None:
    app._show_busy()
    try:
        categories = await app._ledger.categories()
        today = datetime.now(timezone.utc).astimezone().date()
        result = await commit_preview(
            app._ledger,
            app._csv_rows,
            categories=categories,
            today=today,
        )
    except Exception:
        app._hide_busy()
        app._toast(app._t("couldnt_save"))
        return
    app._hide_busy()
    app._csv_step = "pick"
    app._csv_detected = None
    app._csv_bytes = None
    app._toast(app._t("csv_imported", count=result.imported, skipped=result.skipped))
    await app._show_settings()
    app.page.update()


async def add_rule(app, _event: ft.Event[ft.Control] | None = None) -> None:
    keyword = (app._csv_rule_field.value if app._csv_rule_field is not None else "") or app._csv_rule_keyword
    app._csv_rule_keyword = keyword
    try:
        rule = new_rule(keyword, app._csv_rule_category)
    except Exception as exc:
        app._toast(str(exc))
        return
    rules = [item for item in load_rules(app.store_path) if item.keyword.casefold() != rule.keyword.casefold()]
    rules.append(rule)
    save_rules(app.store_path, rules)
    app._csv_rule_keyword = ""
    await _rebuild_preview(app)
    await render_import(app)


def remove_rule(app, keyword: str):
    async def _on_click(_event: ft.Event[ft.Control] | None = None) -> None:
        rules = [item for item in load_rules(app.store_path) if item.keyword.casefold() != keyword.casefold()]
        save_rules(app.store_path, rules)
        await _rebuild_preview(app)
        await render_import(app)

    return _on_click


def toggle_night(app, index: int):
    async def _on_click(_event: ft.Event[ft.Control] | None = None) -> None:
        current = bool(app._csv_night_marks.get(index, False))
        app._csv_night_marks[index] = not current
        await _rebuild_preview(app)
        await render_import(app)

    return _on_click


def toggle_skip(app, index: int):
    async def _on_click(_event: ft.Event[ft.Control] | None = None) -> None:
        row = next((item for item in app._csv_rows if item.index == index), None)
        currently_skipped = bool(row.skip) if row is not None else False
        app._csv_skip_overrides[index] = not currently_skipped
        await _rebuild_preview(app)
        await render_import(app)

    return _on_click


def pick_row_category(app, index: int):
    async def _on_select(event: ft.Event[ft.Control] | None = None) -> None:
        value = None
        if event is not None:
            value = getattr(event.control, "value", None)
        if not value:
            return
        app._csv_category_overrides[index] = str(value)
        categories = await app._ledger.categories()
        picked = next((category for category in categories if category.id == value), None)
        if picked is not None and picked.kind == NIGHT:
            app._csv_night_marks[index] = True
        elif picked is not None:
            app._csv_night_marks[index] = False
        await _rebuild_preview(app)
        await render_import(app)

    return _on_select


def pick_rule_category(app):
    async def _on_select(event: ft.Event[ft.Control] | None = None) -> None:
        value = None
        if event is not None:
            value = getattr(event.control, "value", None)
        if value:
            app._csv_rule_category = str(value)

    return _on_select


async def back_pick(app, _event: ft.Event[ft.Control] | None = None) -> None:
    app._csv_step = "pick"
    await render_import(app)


async def back_map(app, _event: ft.Event[ft.Control] | None = None) -> None:
    app._csv_step = "map"
    await render_import(app)


async def _rebuild_preview(app) -> None:
    detected: DetectedCsv = app._csv_detected
    categories = await app._ledger.categories()
    expenses = await app._ledger.expenses()
    rules = load_rules(app.store_path)
    today = date.today()
    app._csv_rows = build_preview(
        detected,
        mapping=app._csv_mapping or detected.mapping,
        categories=categories,
        rules=rules,
        expenses=expenses,
        today=today,
        night_marks=app._csv_night_marks,
        category_overrides=app._csv_category_overrides,
        skip_overrides=app._csv_skip_overrides,
    )
