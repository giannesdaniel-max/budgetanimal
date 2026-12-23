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

    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        [
            csv_safe_cell("id"),
            csv_safe_cell("night_date"),
            csv_safe_cell("category_id"),
            csv_safe_cell("amount_cents"),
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
            writer.writerow(
                [
                    csv_safe_cell(item.get("id", "")),
                    csv_safe_cell(item.get("night_date", "")),
                    csv_safe_cell(item.get("category_id", "")),
                    csv_safe_cell(item.get("amount_cents", "")),
                    csv_safe_cell(item.get("note", "")),
                    csv_safe_cell(item.get("created_at", "")),
                    csv_safe_cell(item.get("updated_at", "")),
                ]
            )
    return buffer.getvalue()


def write_exports(directory: Path, payload: dict[str, object]) -> tuple[Path, Path]:
    ensure_private_dir(directory)
    json_path = directory / "budget-animal-export.json"
    csv_path = directory / "budget-animal-export.csv"
    atomic_write_bytes(json_path, export_json_bytes(payload))
    atomic_write_bytes(csv_path, export_csv_text(payload).encode("utf-8"))
    return json_path, csv_path
