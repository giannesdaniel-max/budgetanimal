"""Validate a JSON backup before it can replace the live store."""

from __future__ import annotations

import json
from pathlib import Path

from budget_animal.models import ExpenseError
from budget_animal.repository import STORE_VERSION, BudgetDocument, RepositoryError, parse_budget_payload


class RestoreError(ExpenseError):
    """The chosen file is not a usable Budget Animal backup."""


def parse_backup_bytes(raw: bytes) -> BudgetDocument:
    if not raw.strip():
        raise RestoreError("That file is empty.")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise RestoreError("That file is not readable text.") from exc
    return parse_backup_text(text)


def parse_backup_text(text: str) -> BudgetDocument:
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise RestoreError("That file is not valid JSON.") from exc
    if not isinstance(payload, dict):
        raise RestoreError("That file is not a budget backup.")
    version = payload.get("version")
    if version not in {1, 2, 3, 4, STORE_VERSION}:
        raise RestoreError("That backup uses an unsupported version.")
    if version == 1:
        raise RestoreError("Version 1 backups need to be opened as the live store first.")
    try:
        return parse_budget_payload(payload)
    except (RepositoryError, ExpenseError) as exc:
        raise RestoreError("That backup could not be read. Nothing was changed.") from exc


def parse_backup_file(path: Path) -> BudgetDocument:
    try:
        raw = Path(path).read_bytes()
    except OSError as exc:
        raise RestoreError("Couldn't read that backup file.") from exc
    return parse_backup_bytes(raw)
