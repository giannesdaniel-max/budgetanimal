"""Consent, export, and erasure helpers used by Settings."""

from __future__ import annotations

from pathlib import Path

from budget_animal.export import write_exports
from budget_animal.ledger import Ledger
from budget_animal.models import ExpenseError
from budget_animal.repository import BudgetDocument
from budget_animal.restore import parse_backup_bytes, parse_backup_file

CONFIRM_EN = "DELETE"
CONFIRM_EL = "ΔΙΑΓΡΑΦΗ"


def confirmation_matches(typed: str) -> bool:
    cleaned = (typed or "").strip()
    return cleaned in {CONFIRM_EN, CONFIRM_EL}


async def export_personal_data(ledger: Ledger, directory: Path) -> tuple[Path, Path]:
    payload = await ledger.export_payload()
    return write_exports(directory, payload)


async def erase_all_data(ledger: Ledger, typed: str) -> None:
    if not confirmation_matches(typed):
        raise ExpenseError("Type DELETE or ΔΙΑΓΡΑΦΗ to erase everything.")
    await ledger.wipe_all()


async def restore_personal_data(ledger: Ledger, source: Path | bytes) -> BudgetDocument:
    document = parse_backup_bytes(source) if isinstance(source, (bytes, bytearray)) else parse_backup_file(Path(source))
    await ledger.restore_document(document)
    return document
