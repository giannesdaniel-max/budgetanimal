"""Budget storage.

:class:`BudgetRepository` is the port the UI talks to. This milestone stores
one JSON document on this computer: categories, expenses, settings, and
per-night plans. A Supabase implementation can satisfy the same async methods
with one table each and be handed to :class:`budget_animal.ledger.Ledger`.

Writes are atomic (temp file, flush, fsync, replace), keep a ``.bak`` of the
last known good state, and recover from a corrupt primary without crashing.
Optional Fernet encryption wraps the same bytes.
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
    RecurringExpense,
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
    recurring_from_mapping,
    settings_from_mapping,
)
from budget_animal.safe_log import safe_warning
from budget_animal.storage import atomic_write_bytes, copy_backup, ensure_private_dir, restrict_file

STORE_VERSION = 4
MAX_STORE_BYTES = 3_000_000


class RepositoryError(Exception):
    """The store could not be read or written. Saved data is left unchanged."""


class MissingEncryptionKeyError(RepositoryError):
    """The store is encrypted and the key is not available. The file is left unchanged."""


@dataclass(frozen=True, slots=True)
class BudgetDocument:
    categories: list[SpendingCategory]
    expenses: list[Expense]
    settings: Settings
    night_plans: list[NightPlan]
    counter_types: list[CounterType] = field(default_factory=list)
    counter_entries: list[CounterEntry] = field(default_factory=list)
    recurring: list[RecurringExpense] = field(default_factory=list)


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

    async def list_recurring(self) -> list[RecurringExpense]:
        """Saved monthly fixed expenses."""

    async def replace_recurring(self, recurring: list[RecurringExpense]) -> None:
        """Replace the recurring expense list."""

    async def replace_document(self, document: BudgetDocument) -> None:
        """Replace the whole budget. Used by a validated backup restore."""

    async def wipe(self) -> None:
        """Erase every record. Used by GDPR right-to-erasure."""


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
        self.recovery_notice: str | None = None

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

    async def list_recurring(self) -> list[RecurringExpense]:
        return list(self._document.recurring)

    async def replace_recurring(self, recurring: list[RecurringExpense]) -> None:
        self._document = _replace(self._document, recurring=list(recurring))

    async def replace_document(self, document: BudgetDocument) -> None:
        self._document = document

    async def wipe(self) -> None:
        self._document = empty_document()


class JsonFileBudgetRepository:
    """JSON file store.

    A missing file behaves as the default categories and no expenses, and is
    not created until something is saved. A corrupt primary falls back to the
    ``.bak`` copy when one is readable. Startup never raises solely because
    the JSON is damaged; ``recovery_notice`` tells the UI what happened.
    """

    def __init__(self, path: Path, tz: tzinfo | None = None) -> None:
        self.path = Path(path)
        self._tz = tz or datetime.now().astimezone().tzinfo or timezone.utc
        self._document: BudgetDocument | None = None
        self._lock = asyncio.Lock()
        self.recovery_notice: str | None = None
        self._encrypt = False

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
        self._encrypt = bool(settings.encryption_enabled)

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

    async def list_recurring(self) -> list[RecurringExpense]:
        return list((await self._read()).recurring)

    async def replace_recurring(self, recurring: list[RecurringExpense]) -> None:
        await self._mutate(lambda document: _replace(document, recurring=list(recurring)))

    async def replace_document(self, document: BudgetDocument) -> None:
        async with self._lock:
            await asyncio.to_thread(self._replace_document, document)

    async def wipe(self) -> None:
        async with self._lock:
            await asyncio.to_thread(self._wipe_files)
            self._document = empty_document()
            self.recovery_notice = None
            self._encrypt = False

    async def _read(self) -> BudgetDocument:
        async with self._lock:
            return await asyncio.to_thread(self._ensure)

    async def _mutate(self, updater: Callable[[BudgetDocument], BudgetDocument]) -> None:
        async with self._lock:
            await asyncio.to_thread(self._apply, updater)

    def _ensure(self) -> BudgetDocument:
        if self._document is None:
            loaded, migrated, notice = read_budget_file(self.path, tz=self._tz)
            self.recovery_notice = notice
            self._encrypt = bool(loaded.settings.encryption_enabled) or _file_is_encrypted(self.path)
            if migrated and notice is None:
                write_budget_file(self.path, loaded, encrypt=self._encrypt)
            elif notice and loaded is not None:
                # Persist the recovered document so the next launch is clean.
                try:
                    write_budget_file(self.path, loaded, encrypt=self._encrypt)
                except RepositoryError:
                    safe_warning("Recovered the store in memory only.")
            self._document = loaded
        return self._document

    def _apply(self, updater: Callable[[BudgetDocument], BudgetDocument]) -> None:
        updated = updater(self._ensure())
        self._encrypt = bool(updated.settings.encryption_enabled)
        write_budget_file(self.path, updated, encrypt=self._encrypt)
        self._document = updated

    def _replace_document(self, document: BudgetDocument) -> None:
        self._encrypt = bool(document.settings.encryption_enabled)
        write_budget_file(self.path, document, encrypt=self._encrypt)
        self._document = document
        self.recovery_notice = None

    def _wipe_files(self) -> None:
        from budget_animal.crypto import delete_key, key_file_path
        from budget_animal.paths import (
            cards_dir,
            cloud_session_path,
            crash_log_path,
            exports_dir,
            ui_prefs_path,
        )
        from budget_animal.pin import PinStore, pin_sidecar_path

        for candidate in (
            self.path,
            self.path.with_name(self.path.name + ".bak"),
            self.path.with_name(self.path.name + ".tmp"),
            self.path.with_name(self.path.name + ".corrupt"),
            ui_prefs_path(self.path),
            key_file_path(self.path),
            pin_sidecar_path(self.path),
            crash_log_path(self.path),
            cloud_session_path(self.path),
        ):
            try:
                candidate.unlink(missing_ok=True)
            except OSError:
                pass
        _wipe_tree(exports_dir(self.path))
        _wipe_tree(cards_dir(self.path))
        PinStore(self.path).clear()
        delete_key(self.path)


def newest_first(expenses: list[Expense]) -> list[Expense]:
    return sorted(
        expenses,
        key=lambda expense: (expense.night_date, expense.created_at, expense.id),
        reverse=True,
    )


def backup_path(path: Path) -> Path:
    return Path(path).with_name(Path(path).name + ".bak")


def read_budget_file(path: Path, *, tz: tzinfo) -> tuple[BudgetDocument, bool, str | None]:
    """Read the store. Returns ``(document, migrated, recovery_notice)``.

    Does not create the file. A damaged primary recovers from ``.bak`` when
    possible, otherwise from an empty budget, and never raises for corrupt JSON.
    """

    path = Path(path)
    if not path.exists():
        bak = backup_path(path)
        if bak.exists():
            document, migrated, notice = _read_one(bak, tz=tz, source="backup")
            if notice is None:
                return document, True, "Restored the last backup. The main file was missing."
        return empty_document(), False, None

    document, migrated, notice = _read_one(path, tz=tz, source="primary")
    if notice is None:
        return document, migrated, None

    bak = backup_path(path)
    if bak.exists():
        recovered, _migrated, bak_notice = _read_one(bak, tz=tz, source="backup")
        if bak_notice is None:
            _stash_corrupt(path)
            return recovered, True, "The saved file was damaged. Restored the last backup."

    _stash_corrupt(path)
    return empty_document(), False, "The saved file was damaged. Started with an empty list."


def write_budget_file(path: Path, document: BudgetDocument, *, encrypt: bool | None = None) -> None:
    """Atomically replace the store. The previous file stays put if the write fails."""

    path = Path(path)
    payload = document_payload(document)
    text = json.dumps(payload, indent=2) + "\n"
    raw = text.encode("utf-8")
    use_encryption = document.settings.encryption_enabled if encrypt is None else encrypt
    key = None
    if use_encryption:
        from budget_animal.crypto import encrypt_bytes, load_or_create_key

        key = load_or_create_key(path, create=True)
        if key is None:
            raise RepositoryError("Encryption is on, but the key is unavailable. Nothing was saved.")
        raw = encrypt_bytes(raw, key)
    try:
        ensure_private_dir(path.parent)
        if path.exists() and _looks_intact(path):
            copy_backup(path)
        atomic_write_bytes(path, raw)
        restrict_file(path)
        bak = backup_path(path)
        if bak.exists():
            restrict_file(bak)
        if use_encryption and key is not None:
            _protect_backup_after_encrypt(path, key)
    except OSError as exc:
        raise RepositoryError("Couldn't save the budget.") from exc


def document_payload(document: BudgetDocument) -> dict[str, object]:
    return {
        "version": STORE_VERSION,
        "categories": [category.to_dict() for category in _ordered_categories(document.categories)],
        "expenses": [
            expense.to_dict()
            for expense in sorted(document.expenses, key=lambda item: (item.created_at, item.id))
        ],
        "settings": document.settings.to_dict(),
        "night_plans": [
            plan.to_dict() for plan in sorted(document.night_plans, key=lambda item: item.night)
        ],
        "counter_types": [item.to_dict() for item in document.counter_types],
        "counter_entries": [item.to_dict() for item in document.counter_entries],
        "recurring": [item.to_dict() for item in document.recurring],
    }


def parse_budget_payload(payload: dict) -> BudgetDocument:
    """Parse a version 2–4 budget object. Raises when the payload is unusable."""

    return _parse_v2(Path("backup.json"), payload)


def _read_one(path: Path, *, tz: tzinfo, source: str) -> tuple[BudgetDocument, bool, str | None]:
    try:
        size = path.stat().st_size
    except OSError:
        return empty_document(), False, f"Couldn't read the {source} file."
    if size > MAX_STORE_BYTES:
        return empty_document(), False, f"The {source} file is too large."
    try:
        raw = path.read_bytes()
    except OSError:
        return empty_document(), False, f"Couldn't read the {source} file."
    if not raw.strip():
        return empty_document(), False, None
    try:
        text = _decode_store_bytes(path, raw)
    except MissingEncryptionKeyError:
        raise
    except Exception:
        return empty_document(), False, f"Couldn't read the {source} file."
    if text.strip() == "":
        return empty_document(), False, None
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return empty_document(), False, f"The {source} file is not valid JSON."
    if not isinstance(payload, dict):
        return empty_document(), False, f"The {source} file is not a budget."

    version = payload.get("version")
    try:
        if version == 1:
            return _migrate_v1(path, payload, tz), True, None
        if version in {2, 3, STORE_VERSION}:
            document = _parse_v2(path, payload)
            raw_colors = [
                str(item.get("color", "")).upper()
                for item in (payload.get("categories") or [])
                if isinstance(item, dict)
            ]
            parsed_colors = [category.color.upper() for category in document.categories]
            colors_changed = raw_colors != parsed_colors
            return document, version != STORE_VERSION or colors_changed, None
    except (RepositoryError, ExpenseError):
        return empty_document(), False, f"The {source} file could not be parsed."
    return empty_document(), False, f"The {source} file uses an unsupported version."


def _decode_store_bytes(path: Path, raw: bytes) -> str:
    from budget_animal.crypto import decrypt_bytes, is_encrypted_blob, load_or_create_key

    if is_encrypted_blob(raw):
        key = load_or_create_key(path, create=False)
        if key is None:
            raise MissingEncryptionKeyError(
                "The expense file is encrypted, but the encryption key is missing. "
                "Restore the key or set BUDGET_ANIMAL_KEY. Nothing was changed."
            )
        raw = decrypt_bytes(raw, key)
    return raw.decode("utf-8")


def _file_is_encrypted(path: Path) -> bool:
    from budget_animal.crypto import is_encrypted_blob

    try:
        return path.exists() and is_encrypted_blob(path.read_bytes())
    except OSError:
        return False


def _looks_intact(path: Path) -> bool:
    try:
        raw = path.read_bytes()
    except OSError:
        return False
    if not raw.strip():
        return False
    try:
        text = _decode_store_bytes(path, raw)
        payload = json.loads(text)
    except Exception:
        return False
    return isinstance(payload, dict)


def _protect_backup_after_encrypt(path: Path, key: bytes) -> None:
    """Leave no plaintext ``.bak`` after encryption is turned on."""

    from budget_animal.crypto import encrypt_bytes, is_encrypted_blob

    bak = backup_path(path)
    if not bak.exists():
        return
    raw = bak.read_bytes()
    if not raw.strip() or is_encrypted_blob(raw):
        restrict_file(bak)
        return
    atomic_write_bytes(bak, encrypt_bytes(raw, key))
    restrict_file(bak)


def _stash_corrupt(path: Path) -> None:
    if not path.exists():
        return
    corrupt = path.with_name(path.name + ".corrupt")
    try:
        os_replace = __import__("os").replace
        os_replace(path, corrupt)
        restrict_file(corrupt)
    except OSError:
        pass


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
        recurring = _parse_recurring(payload.get("recurring", []))
    except ExpenseError as exc:
        raise RepositoryError(f"Couldn't read {path}: {exc}") from exc
    return BudgetDocument(
        categories=categories,
        expenses=expenses,
        settings=settings,
        night_plans=plans,
        counter_types=counter_types,
        counter_entries=counter_entries,
        recurring=recurring,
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


def migrate_stored_category_colors(categories: list[SpendingCategory]) -> tuple[list[SpendingCategory], bool]:
    """Rewrite old neon defaults. Custom hex values the person picked stay."""

    from dataclasses import replace

    from budget_animal.theme import canonical_category_color

    changed = False
    updated: list[SpendingCategory] = []
    for category in categories:
        mapped = canonical_category_color(category.color)
        if mapped != category.color.upper():
            updated.append(replace(category, color=mapped))
            changed = True
        else:
            updated.append(category)
    return updated, changed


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


def _parse_recurring(raw: object) -> list[RecurringExpense]:
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ExpenseError("recurring expenses are missing.")
    items: list[RecurringExpense] = []
    seen: set[str] = set()
    for item in raw:
        recurring = recurring_from_mapping(item)
        if recurring.id in seen:
            raise ExpenseError(f"duplicate recurring id {recurring.id}.")
        seen.add(recurring.id)
        items.append(recurring)
    return items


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
    recurring: list[RecurringExpense] | None = None,
) -> BudgetDocument:
    return BudgetDocument(
        categories=document.categories if categories is None else categories,
        expenses=document.expenses if expenses is None else expenses,
        settings=document.settings if settings is None else settings,
        night_plans=document.night_plans if night_plans is None else night_plans,
        counter_types=document.counter_types if counter_types is None else counter_types,
        counter_entries=document.counter_entries if counter_entries is None else counter_entries,
        recurring=document.recurring if recurring is None else recurring,
    )


def _wipe_tree(directory: Path) -> None:
    if not directory.exists() or not directory.is_dir():
        return
    for child in directory.iterdir():
        try:
            if child.is_file() or child.is_symlink():
                child.unlink(missing_ok=True)
        except OSError:
            pass
    try:
        directory.rmdir()
    except OSError:
        pass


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
