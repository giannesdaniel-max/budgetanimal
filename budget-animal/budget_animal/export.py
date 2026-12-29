"""GDPR Art. 15/20 export: JSON plus CSV with formula-injection protection."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from budget_animal.sanitize import csv_safe_cell
from budget_animal.storage import atomic_write_bytes, ensure_private_dir


def export_json_bytes(payload: dict[str, object]) -> bytes:
    return (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def export_csv_text(payload: dict[str, object]) -> str:
    """One expenses table. Cells that look like formulas are prefixed with '."""

    categories = _category_index(payload.get("categories"))
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        [
            csv_safe_cell("id"),
            csv_safe_cell("night_date"),
            csv_safe_cell("category_id"),
            csv_safe_cell("category_name"),
            csv_safe_cell("kind"),
            csv_safe_cell("amount_cents"),
            csv_safe_cell("amount_eur"),
            csv_safe_cell("note"),
            csv_safe_cell("created_at"),
            csv_safe_cell("updated_at"),
        ]
    )
    expenses = payload.get("expenses") or []
    if isinstance(expenses, list):
        for item in expenses:
            if not isinstance(item, dict):
                continue
            category_id = str(item.get("category_id", ""))
            category = categories.get(category_id, {})
            writer.writerow(
                [
                    csv_safe_cell(item.get("id", "")),
                    csv_safe_cell(item.get("night_date", "")),
                    csv_safe_cell(category_id),
                    csv_safe_cell(category.get("name", "")),
                    csv_safe_cell(category.get("kind", "")),
                    csv_safe_cell(item.get("amount_cents", "")),
                    csv_safe_cell(_amount_eur(item.get("amount_cents"))),
                    csv_safe_cell(item.get("note", "")),
                    csv_safe_cell(item.get("created_at", "")),
                    csv_safe_cell(item.get("updated_at", "")),
                ]
            )
    return buffer.getvalue()


def export_csv_bytes(payload: dict[str, object]) -> bytes:
    """UTF-8 with BOM so Greek text opens cleanly in Windows Excel."""

    return export_csv_text(payload).encode("utf-8-sig")


def write_exports(directory: Path, payload: dict[str, object]) -> tuple[Path, Path]:
    ensure_private_dir(directory)
    json_path = directory / "budget-animal-export.json"
    csv_path = directory / "budget-animal-export.csv"
    atomic_write_bytes(json_path, export_json_bytes(payload))
    atomic_write_bytes(csv_path, export_csv_bytes(payload))
    return json_path, csv_path


def write_expenses_csv(directory: Path, payload: dict[str, object]) -> Path:
    """Write every expense to a CSV the importer can read back."""

    ensure_private_dir(directory)
    csv_path = directory / "budget-animal-expenses.csv"
    atomic_write_bytes(csv_path, export_csv_bytes(payload))
    return csv_path


def _category_index(raw: object) -> dict[str, dict[str, object]]:
    indexed: dict[str, dict[str, object]] = {}
    if not isinstance(raw, list):
        return indexed
    for item in raw:
        if isinstance(item, dict) and item.get("id"):
            indexed[str(item["id"])] = item
    return indexed


def _amount_eur(raw: object) -> str:
    if isinstance(raw, bool) or not isinstance(raw, int):
        return ""
    sign = "-" if raw < 0 else ""
    cents = abs(raw)
    euros, remainder = divmod(cents, 100)
    return f"{sign}{euros}.{remainder:02d}"
