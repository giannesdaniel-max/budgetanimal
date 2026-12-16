"""Expense storage.

:class:`ExpenseRepository` is the port the UI talks to. Milestone 1 stores a
JSON file on this computer. A Supabase implementation can satisfy the same
async methods later and be handed to :class:`budget_animal.ledger.Ledger`
without changing the screens.

Methods are async so a network store does not have to block Flet's UI thread.
The JSON implementation does its file work in a worker thread.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

from budget_animal.models import Expense, ExpenseError, expense_from_mapping

STORE_VERSION = 1


class RepositoryError(Exception):
    """The store could not be read or written. Saved expenses are left unchanged."""


class ExpenseRepository(Protocol):
    """Load and save expenses. Implementations must keep ids unique."""

    async def list_expenses(self) -> list[Expense]:
        """Return every expense, newest first."""

    async def add_expense(self, expense: Expense) -> None:
        """Persist one expense. Raise if its id is already stored."""

    async def delete_expense(self, expense_id: str) -> bool:
        """Remove one expense. Return False when the id is unknown."""


class InMemoryExpenseRepository:
    """Process-local store used by tests and as a reference implementation."""

    def __init__(self, expenses: Sequence[Expense] | None = None) -> None:
        self._expenses = list(expenses or [])

    async def list_expenses(self) -> list[Expense]:
        return newest_first(self._expenses)

    async def add_expense(self, expense: Expense) -> None:
        if any(item.id == expense.id for item in self._expenses):
            raise RepositoryError(f"Expense {expense.id} is already saved.")
        self._expenses.append(expense)

    async def delete_expense(self, expense_id: str) -> bool:
        kept = [item for item in self._expenses if item.id != expense_id]
        if len(kept) == len(self._expenses):
            return False
        self._expenses = kept
        return True


class JsonFileExpenseRepository:
    """JSON file store. Missing files mean an empty list and are not created until a write."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self._expenses: list[Expense] | None = None
        self._lock = asyncio.Lock()

    async def list_expenses(self) -> list[Expense]:
        async with self._lock:
            expenses = await asyncio.to_thread(self._load)
        return newest_first(expenses)

    async def add_expense(self, expense: Expense) -> None:
        async with self._lock:
            await asyncio.to_thread(self._add, expense)

    async def delete_expense(self, expense_id: str) -> bool:
        async with self._lock:
            return await asyncio.to_thread(self._delete, expense_id)

    def _load(self) -> list[Expense]:
        if self._expenses is None:
            self._expenses = read_expense_file(self.path)
        return list(self._expenses)

    def _add(self, expense: Expense) -> None:
        current = self._current()
        if any(item.id == expense.id for item in current):
            raise RepositoryError(f"Expense {expense.id} is already saved.")
        updated = [*current, expense]
        write_expense_file(self.path, updated)
        self._expenses = updated

    def _delete(self, expense_id: str) -> bool:
        current = self._current()
        updated = [item for item in current if item.id != expense_id]
        if len(updated) == len(current):
            self._expenses = current
            return False
        write_expense_file(self.path, updated)
        self._expenses = updated
        return True

    def _current(self) -> list[Expense]:
        if self._expenses is None:
            self._expenses = read_expense_file(self.path)
        return list(self._expenses)


def newest_first(expenses: Sequence[Expense]) -> list[Expense]:
    return sorted(expenses, key=lambda expense: (expense.created_at, expense.id), reverse=True)


def read_expense_file(path: Path) -> list[Expense]:
    """Read the store. Does not create or rewrite the file."""

    if not path.exists():
        return []
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise RepositoryError(f"Couldn't read {path}.") from exc
    if text.strip() == "":
        return []
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise RepositoryError(f"Couldn't read {path}: it is not valid JSON.") from exc
    if not isinstance(payload, dict) or payload.get("version") != STORE_VERSION:
        raise RepositoryError(f"Couldn't read {path}: unsupported expense file.")
    raw_items = payload.get("expenses")
    if not isinstance(raw_items, list):
        raise RepositoryError(f"Couldn't read {path}: expenses are missing.")

    expenses: list[Expense] = []
    seen: set[str] = set()
    for item in raw_items:
        try:
            expense = expense_from_mapping(item)
        except ExpenseError as exc:
            raise RepositoryError(f"Couldn't read {path}: {exc}") from exc
        if expense.id in seen:
            raise RepositoryError(f"Couldn't read {path}: duplicate id {expense.id}.")
        seen.add(expense.id)
        expenses.append(expense)
    return expenses


def write_expense_file(path: Path, expenses: Sequence[Expense]) -> None:
    """Atomically replace the store. The previous file stays put if the write fails."""

    ordered = sorted(expenses, key=lambda expense: (expense.created_at, expense.id))
    payload = {
        "version": STORE_VERSION,
        "expenses": [expense.to_dict() for expense in ordered],
    }
    text = json.dumps(payload, indent=2) + "\n"
    temporary = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary.write_text(text, encoding="utf-8")
        temporary.replace(path)
    except OSError as exc:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise RepositoryError(f"Couldn't save expenses to {path}.") from exc
