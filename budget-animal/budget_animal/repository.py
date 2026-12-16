"""Budget storage.

:class:`BudgetRepository` is the port the UI talks to. This milestone stores
one JSON document on this computer: categories, expenses, settings, and
per-night plans. A Supabase implementation can satisfy the same async methods
with one table each and be handed to :class:`budget_animal.ledger.Ledger`.

Methods are async so a network store does not have to block Flet's UI thread.
The JSON implementation does its file work in a worker thread.

Version 1 and 2 files are migrated to version 3 on open. A broken file is
never rewritten.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone, tzinfo
from pathlib import Path
from typing import Protocol

from budget_animal.models import (
    DEFAULT_NIGHT_END,
    Expense,
    ExpenseError,
    CounterEntry,
    CounterType,
    NightPlan,
    Settings,
    SpendingCategory,
    counter_entry_from_mapping,
    counter_type_from_mapping,
    category_from_mapping,
    default_categories,
    default_settings,
    expense_from_mapping,
    night_date_for,
    night_plan_from_mapping,
    settings_from_mapping,
)

STORE_VERSION = 3


class RepositoryError(Exception):
    """The store could not be read or written. Saved data is left unchanged."""


@dataclass(frozen=True, slots=True)
class BudgetDocument:
    categories: list[SpendingCategory]
    expenses: list[Expense]
    settings: Settings
    night_plans: list[NightPlan]
    counter_types: list[CounterType] = field(default_factory=list)
    counter_entries: list[CounterEntry] = field(default_factory=list)


class BudgetRepository(Protocol):
    """Load and save the pieces of a budget. Ids stay unique."""

    async def list_categories(self) -> list[SpendingCategory]:
        """Every category, active and archived, in display order."""

    async def replace_categories(self, categories: list[SpendingCategory]) -> None:
        """Replace the whole category list. The caller owns ordering and archival."""

    async def list_expenses(self) -> list[Expense]:
        """Every expense, newest night first."""

    async def add_expense(self, expense: Expense) -> None:
        """Persist one expense. Raise if its id is already stored."""

    async def update_expense(self, expense: Expense) -> None:
        """Replace the expense with this id. Raise if it is missing."""

    async def delete_expense(self, expense_id: str) -> bool:
        """Remove one expense. Return False when the id is unknown."""

    async def get_settings(self) -> Settings:
        """Night end and the default limits."""

    async def save_settings(self, settings: Settings) -> None:
        """Replace settings."""

    async def list_night_plans(self) -> list[NightPlan]:
        """Per-night limit overrides."""

    async def upsert_night_plan(self, plan: NightPlan) -> None:
        """Insert or replace the plan for one night."""

    async def delete_night_plan(self, night) -> bool:
        """Drop the override for one night. Return False if there wasn't one."""

    async def list_counter_types(self) -> list[CounterType]:
        """Optional +1 types. Empty until the person adds one."""

    async def replace_counter_types(self, counter_types: list[CounterType]) -> None:
        """Replace the counter type list."""

    async def list_counter_entries(self) -> list[CounterEntry]:
        """Taps recorded for a counter on a night."""

    async def replace_counter_entries(self, entries: list[CounterEntry]) -> None:
        """Replace every counter tally."""


def empty_document() -> BudgetDocument:
    return BudgetDocument(
        categories=default_categories(),
        expenses=[],
        settings=default_settings(),
        night_plans=[],
    )


class InMemoryBudgetRepository:
    """Process-local store used by tests and as a reference implementation."""

    def __init__(self, document: BudgetDocument | None = None) -> None:
        self._document = document or empty_document()

    async def list_categories(self) -> list[SpendingCategory]:
        return _ordered_categories(self._document.categories)

    async def replace_categories(self, categories: list[SpendingCategory]) -> None:
        self._document = _replace(self._document, categories=_ordered_categories(categories))

    async def list_expenses(self) -> list[Expense]:
        return newest_first(self._document.expenses)

    async def add_expense(self, expense: Expense) -> None:
        self._document = _add_expense(self._document, expense)

    async def update_expense(self, expense: Expense) -> None:
        self._document = _update_expense(self._document, expense)

    async def delete_expense(self, expense_id: str) -> bool:
        updated, removed = _delete_expense(self._document, expense_id)
        self._document = updated
        return removed

    async def get_settings(self) -> Settings:
        return self._document.settings

    async def save_settings(self, settings: Settings) -> None:
        self._document = _replace(self._document, settings=settings)

    async def list_night_plans(self) -> list[NightPlan]:
        return list(self._document.night_plans)

    async def upsert_night_plan(self, plan: NightPlan) -> None:
        self._document = _upsert_plan(self._document, plan)

    async def delete_night_plan(self, night) -> bool:
        updated, removed = _delete_plan(self._document, night)
        self._document = updated
        return removed

    async def list_counter_types(self) -> list[CounterType]:
        return list(self._document.counter_types)

    async def replace_counter_types(self, counter_types: list[CounterType]) -> None:
        self._document = _replace(self._document, counter_types=list(counter_types))

    async def list_counter_entries(self) -> list[CounterEntry]:
        return list(self._document.counter_entries)

    async def replace_counter_entries(self, entries: list[CounterEntry]) -> None:
        self._document = _replace(self._document, counter_entries=list(entries))


class JsonFileBudgetRepository:
    """JSON file store.

    A missing file behaves as the default categories and no expenses, and is
    not created until something is saved. Opening a version 1 file rewrites it
    as version 2. A file that cannot be parsed is left untouched.
    """

    def __init__(self, path: Path, tz: tzinfo | None = None) -> None:
        self.path = Path(path)
        self._tz = tz or datetime.now().astimezone().tzinfo or timezone.utc
        self._document: BudgetDocument | None = None
        self._lock = asyncio.Lock()

    async def list_categories(self) -> list[SpendingCategory]:
        document = await self._read()
        return _ordered_categories(document.categories)

    async def replace_categories(self, categories: list[SpendingCategory]) -> None:
        await self._mutate(
            lambda document: _replace(document, categories=_ordered_categories(categories))
        )

    async def list_expenses(self) -> list[Expense]:
        document = await self._read()
        return newest_first(document.expenses)

    async def add_expense(self, expense: Expense) -> None:
        await self._mutate(lambda document: _add_expense(document, expense))

    async def update_expense(self, expense: Expense) -> None:
        await self._mutate(lambda document: _update_expense(document, expense))

    async def delete_expense(self, expense_id: str) -> bool:
        removed = False

        def apply(document: BudgetDocument) -> BudgetDocument:
            nonlocal removed
            updated, removed = _delete_expense(document, expense_id)
            return updated

        await self._mutate(apply)
        return removed

    async def get_settings(self) -> Settings:
        return (await self._read()).settings

    async def save_settings(self, settings: Settings) -> None:
        await self._mutate(lambda document: _replace(document, settings=settings))

    async def list_night_plans(self) -> list[NightPlan]:
        return list((await self._read()).night_plans)

    async def upsert_night_plan(self, plan: NightPlan) -> None:
        await self._mutate(lambda document: _upsert_plan(document, plan))

    async def delete_night_plan(self, night) -> bool:
        removed = False

        def apply(document: BudgetDocument) -> BudgetDocument:
            nonlocal removed
            updated, removed = _delete_plan(document, night)
            return updated

        await self._mutate(apply)
        return removed

    async def list_counter_types(self) -> list[CounterType]:
        return list((await self._read()).counter_types)

    async def replace_counter_types(self, counter_types: list[CounterType]) -> None:
        await self._mutate(lambda document: _replace(document, counter_types=list(counter_types)))

    async def list_counter_entries(self) -> list[CounterEntry]:
        return list((await self._read()).counter_entries)

    async def replace_counter_entries(self, entries: list[CounterEntry]) -> None:
        await self._mutate(lambda document: _replace(document, counter_entries=list(entries)))

    async def _read(self) -> BudgetDocument:
        async with self._lock:
            return await asyncio.to_thread(self._ensure)

    async def _mutate(self, updater: Callable[[BudgetDocument], BudgetDocument]) -> None:
        async with self._lock:
            await asyncio.to_thread(self._apply, updater)

    def _ensure(self) -> BudgetDocument:
        if self._document is None:
            loaded, migrated = read_budget_file(self.path, tz=self._tz)
            if migrated:
                write_budget_file(self.path, loaded)
            self._document = loaded
        return self._document

    def _apply(self, updater: Callable[[BudgetDocument], BudgetDocument]) -> None:
        updated = updater(self._ensure())
        write_budget_file(self.path, updated)
        self._document = updated


def newest_first(expenses: list[Expense]) -> list[Expense]:
    return sorted(
        expenses,
        key=lambda expense: (expense.night_date, expense.created_at, expense.id),
        reverse=True,
    )


def read_budget_file(path: Path, *, tz: tzinfo) -> tuple[BudgetDocument, bool]:
    """Read the store. Returns ``(document, migrated)``.

    Does not create or rewrite the file. ``migrated`` is true when the caller
    should write the document back as version 2.
    """

    if not path.exists():
        return empty_document(), False
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise RepositoryError(f"Couldn't read {path}.") from exc
    if text.strip() == "":
        return empty_document(), False
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise RepositoryError(f"Couldn't read {path}: it is not valid JSON.") from exc
    if not isinstance(payload, dict):
        raise RepositoryError(f"Couldn't read {path}: unsupported budget file.")

    version = payload.get("version")
    if version == 1:
        return _migrate_v1(path, payload, tz), True
    if version in {2, STORE_VERSION}:
        return _parse_v2(path, payload), version != STORE_VERSION
    raise RepositoryError(f"Couldn't read {path}: unsupported budget file.")


def write_budget_file(path: Path, document: BudgetDocument) -> None:
    """Atomically replace the store. The previous file stays put if the write fails."""

    payload = {
        "version": STORE_VERSION,
        "categories": [category.to_dict() for category in _ordered_categories(document.categories)],
        "expenses": [expense.to_dict() for expense in sorted(document.expenses, key=lambda item: (item.created_at, item.id))],
        "settings": document.settings.to_dict(),
        "night_plans": [
            plan.to_dict() for plan in sorted(document.night_plans, key=lambda item: item.night)
        ],
        "counter_types": [item.to_dict() for item in document.counter_types],
        "counter_entries": [item.to_dict() for item in document.counter_entries],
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
        raise RepositoryError(f"Couldn't save the budget to {path}.") from exc


def _migrate_v1(path: Path, payload: dict, tz: tzinfo) -> BudgetDocument:
    raw_items = payload.get("expenses")
    if not isinstance(raw_items, list):
        raise RepositoryError(f"Couldn't read {path}: expenses are missing.")
    categories = default_categories()
    known = {category.id for category in categories}
    expenses: list[Expense] = []
    seen: set[str] = set()
    for item in raw_items:
        if not isinstance(item, dict):
            raise RepositoryError(f"Couldn't read {path}: an expense is not an object.")
        category_id = item.get("category")
        if not isinstance(category_id, str) or category_id not in known:
            raise RepositoryError(f"Couldn't read {path}: unknown category {category_id!r}.")
        created_raw = item.get("created_at")
        if not isinstance(created_raw, str):
            raise RepositoryError(f"Couldn't read {path}: created_at is missing.")
        try:
            created = _parse_created(created_raw)
        except (ExpenseError, ValueError) as exc:
            raise RepositoryError(f"Couldn't read {path}: {exc}") from exc
        migrated = {
            "id": item.get("id"),
            "amount_cents": item.get("amount_cents"),
            "category_id": category_id,
            "note": item.get("note", ""),
            "created_at": created_raw,
            "night_date": night_date_for(created, DEFAULT_NIGHT_END, tz).isoformat(),
        }
        try:
            expense = expense_from_mapping(migrated)
        except ExpenseError as exc:
            raise RepositoryError(f"Couldn't read {path}: {exc}") from exc
        if expense.id in seen:
            raise RepositoryError(f"Couldn't read {path}: duplicate id {expense.id}.")
        seen.add(expense.id)
        expenses.append(expense)
    return BudgetDocument(
        categories=categories,
        expenses=expenses,
        settings=default_settings(),
        night_plans=[],
    )


def _parse_v2(path: Path, payload: dict) -> BudgetDocument:
    try:
        categories = _parse_categories(payload.get("categories"))
        expenses = _parse_expenses(payload.get("expenses"))
        settings = settings_from_mapping(payload.get("settings"))
        plans = _parse_plans(payload.get("night_plans", []))
        counter_types = _parse_counter_types(payload.get("counter_types", []))
        counter_entries = _parse_counter_entries(payload.get("counter_entries", []))
    except ExpenseError as exc:
        raise RepositoryError(f"Couldn't read {path}: {exc}") from exc
    return BudgetDocument(
        categories=categories,
        expenses=expenses,
        settings=settings,
        night_plans=plans,
        counter_types=counter_types,
        counter_entries=counter_entries,
    )


def _parse_categories(raw: object) -> list[SpendingCategory]:
    if not isinstance(raw, list):
        raise ExpenseError("categories are missing.")
    categories: list[SpendingCategory] = []
    seen: set[str] = set()
    for item in raw:
        category = category_from_mapping(item)
        if category.id in seen:
            raise ExpenseError(f"duplicate category {category.id}.")
        seen.add(category.id)
        categories.append(category)
    return categories


def _parse_expenses(raw: object) -> list[Expense]:
    if not isinstance(raw, list):
        raise ExpenseError("expenses are missing.")
    expenses: list[Expense] = []
    seen: set[str] = set()
    for item in raw:
        expense = expense_from_mapping(item)
        if expense.id in seen:
            raise ExpenseError(f"duplicate id {expense.id}.")
        seen.add(expense.id)
        expenses.append(expense)
    return expenses


def _parse_counter_types(raw: object) -> list[CounterType]:
    if not isinstance(raw, list):
        raise ExpenseError("counter types are missing.")
    return [counter_type_from_mapping(item) for item in raw]


def _parse_counter_entries(raw: object) -> list[CounterEntry]:
    if not isinstance(raw, list):
        raise ExpenseError("counter entries are missing.")
    return [counter_entry_from_mapping(item) for item in raw]


def _parse_plans(raw: object) -> list[NightPlan]:
    if not isinstance(raw, list):
        raise ExpenseError("night plans are missing.")
    plans: list[NightPlan] = []
    seen: set[object] = set()
    for item in raw:
        plan = night_plan_from_mapping(item)
        if plan.night in seen:
            raise ExpenseError(f"duplicate night plan {plan.night.isoformat()}.")
        seen.add(plan.night)
        plans.append(plan)
    return plans


def _parse_created(value: str) -> datetime:
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _ordered_categories(categories: list[SpendingCategory]) -> list[SpendingCategory]:
    return sorted(categories, key=lambda category: (category.position, category.id))


def _replace(
    document: BudgetDocument,
    *,
    categories: list[SpendingCategory] | None = None,
    expenses: list[Expense] | None = None,
    settings: Settings | None = None,
    night_plans: list[NightPlan] | None = None,
    counter_types: list[CounterType] | None = None,
    counter_entries: list[CounterEntry] | None = None,
) -> BudgetDocument:
    return BudgetDocument(
        categories=document.categories if categories is None else categories,
        expenses=document.expenses if expenses is None else expenses,
        settings=document.settings if settings is None else settings,
        night_plans=document.night_plans if night_plans is None else night_plans,
        counter_types=document.counter_types if counter_types is None else counter_types,
        counter_entries=document.counter_entries if counter_entries is None else counter_entries,
    )


def _add_expense(document: BudgetDocument, expense: Expense) -> BudgetDocument:
    if any(item.id == expense.id for item in document.expenses):
        raise RepositoryError(f"Expense {expense.id} is already saved.")
    return _replace(document, expenses=[*document.expenses, expense])


def _update_expense(document: BudgetDocument, expense: Expense) -> BudgetDocument:
    if not any(item.id == expense.id for item in document.expenses):
        raise RepositoryError(f"Expense {expense.id} is not saved.")
    return _replace(
        document,
        expenses=[expense if item.id == expense.id else item for item in document.expenses],
    )


def _delete_expense(document: BudgetDocument, expense_id: str) -> tuple[BudgetDocument, bool]:
    kept = [item for item in document.expenses if item.id != expense_id]
    if len(kept) == len(document.expenses):
        return document, False
    return _replace(document, expenses=kept), True


def _upsert_plan(document: BudgetDocument, plan: NightPlan) -> BudgetDocument:
    rest = [item for item in document.night_plans if item.night != plan.night]
    return _replace(document, night_plans=[*rest, plan])


def _delete_plan(document: BudgetDocument, night) -> tuple[BudgetDocument, bool]:
    kept = [item for item in document.night_plans if item.night != night]
    if len(kept) == len(document.night_plans):
        return document, False
    return _replace(document, night_plans=kept), True
