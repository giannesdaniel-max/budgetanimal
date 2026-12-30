"""Validate a JSON backup before it can replace the live store."""

from __future__ import annotations

import json
from pathlib import Path

from budget_animal.models import ExpenseError
from budget_animal.repository import STORE_VERSION, BudgetDocument, RepositoryError, parse_budget_payload

MAX_BACKUP_BYTES = 2_000_000
MAX_BACKUP_EXPENSES = 20_000
MAX_BACKUP_CATEGORIES = 200
MAX_BACKUP_COUNTERS = 200
MAX_BACKUP_PLANS = 4_000
MAX_BACKUP_RECURRING = 200


class RestoreError(ExpenseError):
    """The chosen file is not a usable Budget Animal backup."""


def parse_backup_bytes(raw: bytes) -> BudgetDocument:
    if not raw.strip():
        raise RestoreError("That file is empty.")
    if len(raw) > MAX_BACKUP_BYTES:
        raise RestoreError("That backup is too large.")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise RestoreError("That file is not readable text.") from exc
    return parse_backup_text(text)


def parse_backup_text(text: str) -> BudgetDocument:
    if len(text.encode("utf-8")) > MAX_BACKUP_BYTES:
        raise RestoreError("That backup is too large.")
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
        document = parse_budget_payload(payload)
    except (RepositoryError, ExpenseError) as exc:
        raise RestoreError("That backup could not be read. Nothing was changed.") from exc
    _reject_oversized_document(document)
    return document


def parse_backup_file(path: Path) -> BudgetDocument:
    target = Path(path)
    try:
        size = target.stat().st_size
    except OSError as exc:
        raise RestoreError("Couldn't read that backup file.") from exc
    if size > MAX_BACKUP_BYTES:
        raise RestoreError("That backup is too large.")
    try:
        raw = target.read_bytes()
    except OSError as exc:
        raise RestoreError("Couldn't read that backup file.") from exc
    return parse_backup_bytes(raw)


def _reject_oversized_document(document: BudgetDocument) -> None:
    if len(document.expenses) > MAX_BACKUP_EXPENSES:
        raise RestoreError("That backup has too many expenses.")
    if len(document.categories) > MAX_BACKUP_CATEGORIES:
        raise RestoreError("That backup has too many categories.")
    if len(document.counter_types) > MAX_BACKUP_COUNTERS or len(document.counter_entries) > MAX_BACKUP_EXPENSES:
        raise RestoreError("That backup has too many counters.")
    if len(document.night_plans) > MAX_BACKUP_PLANS:
        raise RestoreError("That backup has too many night plans.")
    if len(document.recurring) > MAX_BACKUP_RECURRING:
        raise RestoreError("That backup has too many recurring expenses.")
