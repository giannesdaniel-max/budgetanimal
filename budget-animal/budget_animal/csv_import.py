"""Read a bank-statement CSV, map columns, preview rows, and import expenses.

Imported rows land on the statement date. A daily category never counts as
night spending. A night-out category is used only when the person marks that
row as night in the preview.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, replace
from datetime import date, datetime, time, timezone
from pathlib import Path

from budget_animal.csv_rules import CategoryRule, match_rule
from budget_animal.errors import ExpenseError
from budget_animal.kinds import DAILY, NIGHT
from budget_animal.ledger import Ledger
from budget_animal.models import (
    MAX_AMOUNT_CENTS,
    MAX_NOTE_LENGTH,
    Expense,
    SpendingCategory,
)
from budget_animal.sanitize import sanitize_optional_text

_ENCODINGS = ("utf-8-sig", "utf-8", "cp1253", "cp1252", "latin-1")
_DELIMITERS = (",", ";", "\t", "|")

_DATE_HEADERS = {
    "date",
    "dated",
    "booking date",
    "booking_date",
    "value date",
    "value_date",
    "transaction date",
    "transaction_date",
    "posted",
    "posted date",
    "night_date",
    "ημερομηνια",
    "ημερομηνία",
    "ημ/νια",
    "ημνια",
}
_DESCRIPTION_HEADERS = {
    "description",
    "details",
    "memo",
    "narrative",
    "payee",
    "merchant",
    "note",
    "notes",
    "reference",
    "περιγραφη",
    "περιγραφή",
    "αιτιολογια",
    "αιτιολογία",
    "σχολιο",
    "σχόλιο",
}
_AMOUNT_HEADERS = {
    "amount",
    "value",
    "sum",
    "amount_eur",
    "amount eur",
    "ποσο",
    "ποσό",
    "αξια",
    "αξία",
}
_CENTS_HEADERS = {"amount_cents", "cents"}
_DEBIT_HEADERS = {
    "debit",
    "withdrawal",
    "withdrawals",
    "money out",
    "out",
    "χρεωση",
    "χρέωση",
    "εξοδος",
    "έξοδος",
}
_CREDIT_HEADERS = {
    "credit",
    "deposit",
    "deposits",
    "money in",
    "in",
    "πιστωση",
    "πίστωση",
    "εσοδο",
    "έσοδο",
}
_CATEGORY_HEADERS = {
    "category",
    "category_name",
    "category name",
    "category_id",
    "κατηγορια",
    "κατηγορία",
}

_MONTHS = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
    "ιαν": 1,
    "φεβ": 2,
    "μαρ": 3,
    "απρ": 4,
    "μαι": 5,
    "μαϊ": 5,
    "ιουν": 6,
    "ιουλ": 7,
    "αυγ": 8,
    "σεπ": 9,
    "οκτ": 10,
    "νοε": 11,
    "δεκ": 12,
}

_DATE_ISO = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})")
_DATE_DMY = re.compile(r"^(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})")
_DATE_NAMED = re.compile(
    r"^(\d{1,2})\s+([A-Za-zΑ-Ωα-ωάέήίόύώϊϋΐΰ]+)\s+(\d{2,4})",
    re.IGNORECASE,
)
_CURRENCY_JUNK = re.compile(r"[€$£¥]|eur|usd|gbp|chf|jpy|\s", re.IGNORECASE)


class CsvImportError(ExpenseError):
    """The chosen file cannot be read as a statement."""


@dataclass(frozen=True, slots=True)
class ColumnMapping:
    date: int | None = None
    description: int | None = None
    amount: int | None = None
    category: int | None = None
    debit: int | None = None
    credit: int | None = None
    amount_is_cents: bool = False

    def ready(self) -> bool:
        has_amount = self.amount is not None or self.debit is not None or self.credit is not None
        return self.date is not None and has_amount


@dataclass(frozen=True, slots=True)
class DetectedCsv:
    encoding: str
    delimiter: str
    headers: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    mapping: ColumnMapping
    date_order: str
    decimal_comma: bool
    has_header: bool


@dataclass(frozen=True, slots=True)
class PreviewRow:
    index: int
    raw_date: str
    night_date: date | None
    description: str
    amount_cents: int | None
    category_id: str
    suggested_night: bool
    mark_as_night: bool
    duplicate: bool
    skip: bool
    skip_reason: str
    error: str | None

    @property
    def importable(self) -> bool:
        return (
            not self.skip
            and self.error is None
            and self.amount_cents is not None
            and not self.duplicate
        )


@dataclass(frozen=True, slots=True)
class ImportResult:
    imported: int
    skipped: int
    duplicates: int


def read_csv_bytes(raw: bytes) -> DetectedCsv:
    if not raw or not raw.strip():
        raise CsvImportError("That file is empty.")
    text, encoding = _decode(raw)
    delimiter = detect_delimiter(text)
    table = _read_table(text, delimiter)
    if not table:
        raise CsvImportError("That file has no rows.")
    has_header = _looks_like_header(table[0])
    if has_header:
        headers = tuple(_clean_header(cell, index) for index, cell in enumerate(table[0]))
        body = table[1:]
    else:
        width = max(len(row) for row in table)
        headers = tuple(f"Column {index + 1}" for index in range(width))
        body = table
    rows = tuple(_pad(row, len(headers)) for row in body if any(cell.strip() for cell in row))
    if not rows:
        raise CsvImportError("That file has no expense rows.")
    mapping = guess_mapping(headers, rows)
    date_order = detect_date_order(_column_values(rows, mapping.date))
    decimal_comma = detect_decimal_comma(
        _column_values(rows, mapping.amount)
        + _column_values(rows, mapping.debit)
        + _column_values(rows, mapping.credit)
    )
    return DetectedCsv(
        encoding=encoding,
        delimiter=delimiter,
        headers=headers,
        rows=rows,
        mapping=mapping,
        date_order=date_order,
        decimal_comma=decimal_comma,
        has_header=has_header,
    )


def read_csv_file(path: Path) -> DetectedCsv:
    try:
        raw = Path(path).read_bytes()
    except OSError as exc:
        raise CsvImportError("Couldn't read that CSV file.") from exc
    return read_csv_bytes(raw)


def detect_delimiter(text: str) -> str:
    sample = "\n".join(text.splitlines()[:12])
    best = ","
    best_score = -1
    for delimiter in _DELIMITERS:
        try:
            rows = list(csv.reader(io.StringIO(sample), delimiter=delimiter))
        except csv.Error:
            continue
        widths = [len(row) for row in rows if any(cell.strip() for cell in row)]
        if not widths:
            continue
        typical = max(set(widths), key=widths.count)
        if typical < 2:
            continue
        consistent = sum(1 for width in widths if width == typical)
        score = typical * 10 + consistent
        if score > best_score:
            best = delimiter
            best_score = score
    return best


def guess_mapping(headers: tuple[str, ...], rows: tuple[tuple[str, ...], ...]) -> ColumnMapping:
    folded = [_fold_header(header) for header in headers]
    date_i = _first_header(folded, _DATE_HEADERS)
    desc_i = _first_header(folded, _DESCRIPTION_HEADERS)
    cents_i = _first_header(folded, _CENTS_HEADERS)
    amount_i = cents_i if cents_i is not None else _first_header(folded, _AMOUNT_HEADERS)
    debit_i = _first_header(folded, _DEBIT_HEADERS)
    credit_i = _first_header(folded, _CREDIT_HEADERS)
    category_i = _first_header(folded, _CATEGORY_HEADERS)
    if date_i is None:
        date_i = _guess_date_column(rows)
    if amount_i is None and debit_i is None:
        amount_i = _guess_amount_column(rows, skip={date_i})
    if desc_i is None:
        desc_i = _guess_description_column(rows, skip={date_i, amount_i, debit_i, credit_i, category_i})
    return ColumnMapping(
        date=date_i,
        description=desc_i,
        amount=amount_i,
        category=category_i,
        debit=debit_i,
        credit=credit_i,
        amount_is_cents=cents_i is not None and amount_i == cents_i,
    )


def detect_date_order(values: list[str]) -> str:
    dmy = 0
    mdy = 0
    iso = 0
    for raw in values:
        text = raw.strip()
        if not text:
            continue
        if _DATE_ISO.match(text):
            iso += 1
            continue
        match = _DATE_DMY.match(text)
        if match is None:
            continue
        first, second = int(match.group(1)), int(match.group(2))
        if first > 12 and second <= 12:
            dmy += 1
        elif second > 12 and first <= 12:
            mdy += 1
    if mdy > dmy and mdy > iso:
        return "mdy"
    if iso > dmy and iso > mdy:
        return "ymd"
    return "dmy"


def detect_decimal_comma(values: list[str]) -> bool:
    comma_decimal = 0
    dot_decimal = 0
    for raw in values:
        text = _CURRENCY_JUNK.sub("", raw.strip())
        if not text:
            continue
        if "," in text and "." in text:
            if text.rfind(",") > text.rfind("."):
                comma_decimal += 1
            else:
                dot_decimal += 1
            continue
        if "," in text:
            frac = text.rsplit(",", 1)[-1]
            if frac.isdigit() and len(frac) <= 2:
                comma_decimal += 1
            continue
        if "." in text:
            frac = text.rsplit(".", 1)[-1]
            if frac.isdigit() and len(frac) <= 2:
                dot_decimal += 1
    return comma_decimal > dot_decimal


def parse_statement_date(raw: str, date_order: str = "dmy") -> date:
    text = (raw or "").strip()
    if not text:
        raise CsvImportError("Date is missing.")
    iso = _DATE_ISO.match(text)
    if iso:
        return _safe_date(int(iso.group(1)), int(iso.group(2)), int(iso.group(3)))
    named = _DATE_NAMED.match(text)
    if named:
        month = _MONTHS.get(_fold_header(named.group(2)))
        if month is None:
            raise CsvImportError("Date is invalid.")
        year = _full_year(int(named.group(3)))
        return _safe_date(year, month, int(named.group(1)))
    match = _DATE_DMY.match(text)
    if match is None:
        raise CsvImportError("Date is invalid.")
    first, second, year = int(match.group(1)), int(match.group(2)), _full_year(int(match.group(3)))
    if date_order == "mdy":
        month, day = first, second
    elif date_order == "ymd":
        # 2026.12.13 already handled as ISO-like with dots? keep DMY fallback
        year, month, day = _full_year(first) if first > 31 else year, first, second
        if first > 31:
            return _safe_date(year, second, int(match.group(3)))
        month, day = first, second
    else:
        day, month = first, second
    return _safe_date(year, month, day)


def parse_statement_amount(
    raw: str,
    *,
    decimal_comma: bool,
    amount_is_cents: bool = False,
) -> tuple[int, str]:
    """Return ``(cents, kind)`` where kind is ``debit``, ``credit``, or ``zero``."""

    text = (raw or "").strip()
    if not text:
        raise CsvImportError("Amount is missing.")
    kind = "debit"
    if text.startswith("(") and text.endswith(")"):
        text = text[1:-1].strip()
        kind = "debit"
    if text.endswith("-"):
        text = text[:-1].strip()
        kind = "debit"
    if text.startswith("+"):
        text = text[1:].strip()
        kind = "credit"
    elif text.startswith("-"):
        text = text[1:].strip()
        kind = "debit"
    text = _CURRENCY_JUNK.sub("", text)
    if not text:
        raise CsvImportError("Amount is missing.")
    if amount_is_cents:
        if not re.fullmatch(r"\d+", text):
            raise CsvImportError("Amount is invalid.")
        cents = int(text)
    else:
        cents = _amount_to_cents(text, decimal_comma=decimal_comma)
    if cents == 0:
        return 0, "zero"
    if cents < 0:
        return abs(cents), "debit"
    return cents, kind


def default_daily_category(categories: list[SpendingCategory]) -> SpendingCategory:
    active = [category for category in categories if not category.archived]
    for category in active:
        if category.id == "other" and category.kind == DAILY:
            return category
    for category in active:
        if category.kind == DAILY:
            return category
    if active:
        return active[0]
    raise CsvImportError("Add a category before importing.")


def duplicate_key(night: date, amount_cents: int, description: str) -> tuple[str, int, str]:
    return (night.isoformat(), amount_cents, _normalize_note(description))


def existing_duplicate_keys(expenses: list[Expense]) -> set[tuple[str, int, str]]:
    return {duplicate_key(expense.night_date, expense.amount_cents, expense.note) for expense in expenses}


def build_preview(
    detected: DetectedCsv,
    *,
    mapping: ColumnMapping | None = None,
    categories: list[SpendingCategory],
    rules: list[CategoryRule],
    expenses: list[Expense],
    today: date,
    date_order: str | None = None,
    decimal_comma: bool | None = None,
    night_marks: dict[int, bool] | None = None,
    category_overrides: dict[int, str] | None = None,
    skip_overrides: dict[int, bool] | None = None,
) -> list[PreviewRow]:
    chosen = mapping or detected.mapping
    if not chosen.ready():
        raise CsvImportError("Map the date and amount columns.")
    order = date_order or detected.date_order
    comma = detected.decimal_comma if decimal_comma is None else decimal_comma
    fallback = default_daily_category(categories)
    by_id = {category.id: category for category in categories}
    by_name = {category.name.casefold(): category for category in categories if not category.archived}
    seen = existing_duplicate_keys(expenses)
    file_seen: set[tuple[str, int, str]] = set()
    marks = night_marks or {}
    overrides = category_overrides or {}
    skips = skip_overrides or {}
    preview: list[PreviewRow] = []
    for index, row in enumerate(detected.rows):
        raw_date = _cell(row, chosen.date)
        description = sanitize_optional_text(_cell(row, chosen.description), max_length=MAX_NOTE_LENGTH)
        category_cell = _cell(row, chosen.category)
        amount_cents: int | None = None
        error: str | None = None
        skip_reason = ""
        night: date | None = None
        try:
            night = parse_statement_date(raw_date, order)
        except CsvImportError as exc:
            error = str(exc)
        amount_kind = "debit"
        try:
            amount_cents, amount_kind = _row_amount(row, chosen, comma)
        except CsvImportError as exc:
            error = error or str(exc)
        if amount_kind == "credit":
            skip_reason = "income"
        elif amount_kind == "zero":
            skip_reason = "zero"
        if night is not None and night > today:
            skip_reason = skip_reason or "future"
        if amount_cents is not None and amount_cents > MAX_AMOUNT_CENTS:
            error = error or "Amount is too large."
        suggested, suggested_night = _suggest_category(
            description=description,
            category_cell=category_cell,
            rules=rules,
            by_id=by_id,
            by_name=by_name,
            fallback=fallback,
        )
        mark = bool(marks.get(index, False))
        category_id = overrides.get(index, suggested.id)
        picked = by_id.get(category_id, fallback)
        if picked.archived:
            picked = fallback
        if picked.kind == NIGHT and not mark:
            # Keep the suggestion visible, but import as daily until marked.
            category_id = fallback.id
            suggested_night = True
        elif mark and picked.kind != NIGHT:
            night_pick = _night_category(categories, suggested if suggested.kind == NIGHT else None)
            if night_pick is not None:
                category_id = night_pick.id
                picked = night_pick
        duplicate = False
        if night is not None and amount_cents:
            key = duplicate_key(night, amount_cents, description)
            duplicate = key in seen or key in file_seen
            file_seen.add(key)
        skip = bool(skips.get(index, False)) or bool(skip_reason) or duplicate or error is not None
        preview.append(
            PreviewRow(
                index=index,
                raw_date=raw_date,
                night_date=night,
                description=description,
                amount_cents=amount_cents,
                category_id=category_id,
                suggested_night=suggested_night,
                mark_as_night=mark,
                duplicate=duplicate,
                skip=skip,
                skip_reason=skip_reason or ("duplicate" if duplicate else ("error" if error else "")),
                error=error,
            )
        )
    return preview


async def commit_preview(
    ledger: Ledger,
    rows: list[PreviewRow],
    *,
    categories: list[SpendingCategory],
    today: date,
    now: datetime | None = None,
) -> ImportResult:
    fallback = default_daily_category(categories)
    by_id = {category.id: category for category in categories}
    imported = 0
    skipped = 0
    duplicates = 0
    moment = now or datetime.now(timezone.utc)
    for row in rows:
        if row.duplicate:
            duplicates += 1
            skipped += 1
            continue
        if not row.importable:
            skipped += 1
            continue
        night = row.night_date
        if night is None or night > today or row.amount_cents is None:
            skipped += 1
            continue
        category = by_id.get(row.category_id, fallback)
        if category.kind == NIGHT and not row.mark_as_night:
            category = fallback
        if category.kind == DAILY and row.mark_as_night:
            night_pick = _night_category(categories, None)
            if night_pick is not None:
                category = night_pick
        created = datetime.combine(night, time(12, 0), tzinfo=timezone.utc)
        await ledger.log(
            category_id=category.id,
            amount_cents=row.amount_cents,
            note=row.description,
            created_at=created,
            night_date=night,
            now=moment,
        )
        imported += 1
    return ImportResult(imported=imported, skipped=skipped, duplicates=duplicates)


def apply_mapping(detected: DetectedCsv, mapping: ColumnMapping) -> DetectedCsv:
    date_order = detect_date_order(_column_values(detected.rows, mapping.date))
    decimal_comma = detect_decimal_comma(
        _column_values(detected.rows, mapping.amount)
        + _column_values(detected.rows, mapping.debit)
        + _column_values(detected.rows, mapping.credit)
    )
    return replace(detected, mapping=mapping, date_order=date_order, decimal_comma=decimal_comma)


def _row_amount(row: tuple[str, ...], mapping: ColumnMapping, decimal_comma: bool) -> tuple[int, str]:
    if mapping.debit is not None or mapping.credit is not None:
        debit_raw = _cell(row, mapping.debit)
        credit_raw = _cell(row, mapping.credit)
        if debit_raw.strip():
            cents, _kind = parse_statement_amount(
                debit_raw, decimal_comma=decimal_comma, amount_is_cents=mapping.amount_is_cents
            )
            return cents, "debit" if cents else "zero"
        if credit_raw.strip():
            cents, _kind = parse_statement_amount(
                credit_raw, decimal_comma=decimal_comma, amount_is_cents=mapping.amount_is_cents
            )
            return cents, "credit" if cents else "zero"
        raise CsvImportError("Amount is missing.")
    return parse_statement_amount(
        _cell(row, mapping.amount),
        decimal_comma=decimal_comma,
        amount_is_cents=mapping.amount_is_cents,
    )


def _suggest_category(
    *,
    description: str,
    category_cell: str,
    rules: list[CategoryRule],
    by_id: dict[str, SpendingCategory],
    by_name: dict[str, SpendingCategory],
    fallback: SpendingCategory,
) -> tuple[SpendingCategory, bool]:
    picked: SpendingCategory | None = None
    if category_cell.strip():
        folded = category_cell.strip().casefold()
        picked = by_id.get(category_cell.strip()) or by_name.get(folded)
    if picked is None:
        rule = match_rule(description, rules)
        if rule is not None:
            picked = by_id.get(rule.category_id)
    if picked is None or picked.archived:
        picked = fallback
    return picked, picked.kind == NIGHT


def _night_category(
    categories: list[SpendingCategory],
    preferred: SpendingCategory | None,
) -> SpendingCategory | None:
    if preferred is not None and preferred.kind == NIGHT and not preferred.archived:
        return preferred
    for category in categories:
        if not category.archived and category.kind == NIGHT:
            return category
    return None


def _amount_to_cents(text: str, *, decimal_comma: bool) -> int:
    cleaned = text.replace("'", "").replace(" ", "")
    if decimal_comma:
        cleaned = cleaned.replace(".", "")
        cleaned = cleaned.replace(",", ".")
    else:
        if cleaned.count(",") and cleaned.count("."):
            cleaned = cleaned.replace(",", "")
        elif cleaned.count(",") == 1 and cleaned.count(".") == 0:
            frac = cleaned.rsplit(",", 1)[-1]
            if len(frac) <= 2:
                cleaned = cleaned.replace(",", ".")
            else:
                cleaned = cleaned.replace(",", "")
        else:
            cleaned = cleaned.replace(",", "")
    if cleaned.count(".") > 1:
        raise CsvImportError("Amount is invalid.")
    if not re.fullmatch(r"\d+(?:\.\d*)?|\.\d+", cleaned):
        raise CsvImportError("Amount is invalid.")
    whole, _, fraction = cleaned.partition(".")
    if len(fraction) > 2:
        # Bank files sometimes carry extra precision; round half-up to cents.
        extra = fraction[2:]
        fraction = fraction[:2]
        cents = int(whole or "0") * 100 + int((fraction + "00")[:2])
        if extra and extra[0] >= "5":
            cents += 1
        return cents
    fraction = (fraction + "00")[:2]
    return int(whole or "0") * 100 + int(fraction)


def _decode(raw: bytes) -> tuple[str, str]:
    for encoding in _ENCODINGS:
        try:
            return raw.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "replace"), "utf-8"


def _read_table(text: str, delimiter: str) -> list[list[str]]:
    try:
        return list(csv.reader(io.StringIO(text), delimiter=delimiter))
    except csv.Error as exc:
        raise CsvImportError("That file is not a readable CSV.") from exc


def _looks_like_header(row: list[str]) -> bool:
    folded = {_fold_header(cell) for cell in row if cell.strip()}
    known = (
        _DATE_HEADERS
        | _DESCRIPTION_HEADERS
        | _AMOUNT_HEADERS
        | _CENTS_HEADERS
        | _DEBIT_HEADERS
        | _CREDIT_HEADERS
        | _CATEGORY_HEADERS
        | {"id", "kind", "created_at", "updated_at"}
    )
    return bool(folded & known)


def _clean_header(cell: str, index: int) -> str:
    text = " ".join((cell or "").strip().split())
    return text or f"Column {index + 1}"


def _fold_header(value: str) -> str:
    return " ".join((value or "").strip().casefold().replace("_", " ").split())


def _first_header(folded: list[str], names: set[str]) -> int | None:
    wanted = {_fold_header(name) for name in names}
    for index, header in enumerate(folded):
        if header in wanted:
            return index
    return None


def _guess_date_column(rows: tuple[tuple[str, ...], ...]) -> int | None:
    width = max((len(row) for row in rows), default=0)
    best: tuple[int, int] | None = None
    for index in range(width):
        hits = 0
        for row in rows[:20]:
            cell = row[index] if index < len(row) else ""
            try:
                parse_statement_date(cell, "dmy")
            except CsvImportError:
                continue
            hits += 1
        if hits and (best is None or hits > best[1]):
            best = (index, hits)
    return None if best is None else best[0]


def _guess_amount_column(rows: tuple[tuple[str, ...], ...], skip: set[int | None]) -> int | None:
    width = max((len(row) for row in rows), default=0)
    best: tuple[int, int] | None = None
    for index in range(width):
        if index in skip:
            continue
        hits = 0
        for row in rows[:20]:
            cell = row[index] if index < len(row) else ""
            try:
                parse_statement_amount(cell, decimal_comma=False)
            except CsvImportError:
                try:
                    parse_statement_amount(cell, decimal_comma=True)
                except CsvImportError:
                    continue
            hits += 1
        if hits and (best is None or hits > best[1]):
            best = (index, hits)
    return None if best is None else best[0]


def _guess_description_column(rows: tuple[tuple[str, ...], ...], skip: set[int | None]) -> int | None:
    width = max((len(row) for row in rows), default=0)
    best: tuple[int, float] | None = None
    for index in range(width):
        if index in skip:
            continue
        lengths = [len((row[index] if index < len(row) else "").strip()) for row in rows[:20]]
        if not lengths:
            continue
        avg = sum(lengths) / len(lengths)
        if avg and (best is None or avg > best[1]):
            best = (index, avg)
    return None if best is None else best[0]


def _column_values(rows: tuple[tuple[str, ...], ...], index: int | None) -> list[str]:
    if index is None:
        return []
    return [_cell(row, index) for row in rows]


def _cell(row: tuple[str, ...], index: int | None) -> str:
    if index is None or index < 0 or index >= len(row):
        return ""
    return row[index]


def _pad(row: list[str], width: int) -> tuple[str, ...]:
    values = list(row) + [""] * max(0, width - len(row))
    return tuple(values[:width])


def _safe_date(year: int, month: int, day: int) -> date:
    try:
        return date(year, month, day)
    except ValueError as exc:
        raise CsvImportError("Date is invalid.") from exc


def _full_year(year: int) -> int:
    if year < 100:
        return 2000 + year
    return year


def _normalize_note(note: str) -> str:
    return " ".join((note or "").casefold().split())
