"""Use cases the screens call. Storage stays behind :class:`BudgetRepository`."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, datetime, time, timezone, tzinfo
from uuid import uuid4

from budget_animal.kinds import NIGHT, default_entry_date
from budget_animal.limits import LimitCrossing, LimitLevel, limit_crossing, limit_level
from budget_animal.models import (
    CounterEntry,
    CounterType,
    Expense,
    ExpenseError,
    NightPlan,
    RecurringExpense,
    Settings,
    SpendingCategory,
    new_category,
    new_counter_type,
    new_expense,
    new_recurring_expense,
    parse_limit_to_cents,
    utc_now_iso,
)
from budget_animal.sanitize import MAX_COUNTER_COUNT
from budget_animal.months import month_end, month_key, previous_month
from budget_animal.pacing import PaceSnapshot, category_share, month_pace
from budget_animal.repository import BudgetDocument, BudgetRepository, document_payload


@dataclass(frozen=True, slots=True)
class LimitWarning:
    """An entry moved one budget into the near band or over the limit."""

    scope: str
    crossing: LimitCrossing
    spent_cents: int
    limit_cents: int
    night: date | None = None
    year: int | None = None
    month: int | None = None


@dataclass(frozen=True, slots=True)
class LogResult:
    expense: Expense
    warnings: tuple[LimitWarning, ...]


@dataclass(frozen=True, slots=True)
class Progress:
    spent_cents: int
    limit_cents: int | None
    level: LimitLevel


@dataclass(frozen=True, slots=True)
class HomeSnapshot:
    tonight: date
    night: Progress
    month_year: int
    month: int
    month_progress: Progress
    using_plan: bool
    night_end: time | None = None


class Ledger:
    def __init__(self, repository: BudgetRepository, tz: tzinfo | None = None) -> None:
        self._repository = repository
        self._tz = tz or datetime.now().astimezone().tzinfo or timezone.utc

    @property
    def recovery_notice(self) -> str | None:
        return getattr(self._repository, "recovery_notice", None)

    async def log(
        self,
        *,
        category_id: str,
        amount_cents: int,
        note: str = "",
        created_at: datetime | None = None,
        night_date: date | None = None,
        expense_id: str | None = None,
        now: datetime | None = None,
    ) -> LogResult:
        """Validate, then persist. An invalid draft never reaches the store."""

        settings = await self._repository.get_settings()
        categories = await self._repository.list_categories()
        category = self._require_category(categories, category_id, allow_archived=False)
        moment = now or datetime.now(timezone.utc)
        when = created_at or moment
        evening = night_date if night_date is not None else default_entry_date(category.kind, when, self._tz)
        self._require_started(evening, _latest_allowed(moment, self._tz))

        expense = new_expense(
            amount_cents=amount_cents,
            category_id=category_id,
            note=note,
            created_at=when,
            night_date=evening,
            expense_id=expense_id,
        )
        warnings = await self._warnings_for(expense, previous=None, settings=settings)
        await self._repository.add_expense(expense)
        return LogResult(expense=expense, warnings=warnings)

    async def update(
        self,
        expense_id: str,
        *,
        category_id: str,
        amount_cents: int,
        note: str = "",
        night_date: date,
        now: datetime | None = None,
    ) -> LogResult:
        existing = await self._find(expense_id)
        if existing is None:
            raise ExpenseError("That expense is no longer saved.")
        categories = await self._repository.list_categories()
        self._require_category(
            categories,
            category_id,
            allow_archived=category_id == existing.category_id,
        )
        settings = await self._repository.get_settings()
        moment = now or datetime.now(timezone.utc)
        self._require_started(night_date, _latest_allowed(moment, self._tz))
        updated = new_expense(
            amount_cents=amount_cents,
            category_id=category_id,
            note=note,
            created_at=existing.created_at,
            night_date=night_date,
            expense_id=existing.id,
            updated_at=moment,
        )
        warnings = await self._warnings_for(updated, previous=existing, settings=settings)
        await self._repository.update_expense(updated)
        return LogResult(expense=updated, warnings=warnings)

    async def delete(self, expense_id: str) -> Expense | None:
        """Remove an expense and return it so the UI can offer undo."""

        match = await self._find(expense_id)
        if match is None:
            return None
        removed = await self._repository.delete_expense(expense_id)
        if not removed:
            return None
        return match

    async def restore(self, expense: Expense) -> LogResult:
        """Put back an expense that was just removed, keeping its original id."""

        settings = await self._repository.get_settings()
        warnings = await self._warnings_for(expense, previous=None, settings=settings)
        await self._repository.add_expense(expense)
        return LogResult(expense=expense, warnings=warnings)

    async def expenses(self) -> list[Expense]:
        return await self._repository.list_expenses()

    async def categories(self) -> list[SpendingCategory]:
        return await self._repository.list_categories()

    async def active_categories(self) -> list[SpendingCategory]:
        return [category for category in await self.categories() if not category.archived]

    async def settings(self) -> Settings:
        return await self._repository.get_settings()

    async def pace(
        self,
        *,
        now: datetime | None = None,
        year: int | None = None,
        month: int | None = None,
    ) -> PaceSnapshot:
        moment = now or datetime.now(timezone.utc)
        local = moment.astimezone(self._tz)
        view_year = local.year if year is None else year
        view_month = local.month if month is None else month
        settings = await self._repository.get_settings()
        expenses = await self._repository.list_expenses()
        spent = _sum_month(expenses, view_year, view_month)
        today = local.date()
        if (view_year, view_month) != (local.year, local.month):
            today = month_end(view_year, view_month)
        return month_pace(today=today, spent_cents=spent, limit_cents=settings.month_limit_cents)

    async def category_breakdown(
        self,
        *,
        now: datetime | None = None,
        year: int | None = None,
        month: int | None = None,
    ) -> list[tuple[SpendingCategory, int, int]]:
        """Active categories with month cents and percent of the month."""

        moment = now or datetime.now(timezone.utc)
        local = moment.astimezone(self._tz)
        view_year = local.year if year is None else year
        view_month = local.month if month is None else month
        expenses = await self._repository.list_expenses()
        categories = [item for item in await self._repository.list_categories() if not item.archived]
        totals: dict[str, int] = {}
        for expense in expenses:
            if expense.night_date.year == view_year and expense.night_date.month == view_month:
                totals[expense.category_id] = totals.get(expense.category_id, 0) + expense.amount_cents
        month_total = sum(totals.values())
        return [
            (category, totals.get(category.id, 0), category_share(totals.get(category.id, 0), month_total))
            for category in categories
        ]

    async def month_comparison(
        self,
        *,
        now: datetime | None = None,
        year: int | None = None,
        month: int | None = None,
    ) -> tuple[int, int]:
        """Spent cents for the viewed month and the month before it."""

        moment = now or datetime.now(timezone.utc)
        local = moment.astimezone(self._tz)
        view_year = local.year if year is None else year
        view_month = local.month if month is None else month
        expenses = await self._repository.list_expenses()
        current = _sum_month(expenses, view_year, view_month)
        prev_year, prev_month = previous_month(view_year, view_month)
        previous = _sum_month(expenses, prev_year, prev_month)
        return current, previous

    async def recent_amounts(self, *, limit: int = 3) -> list[int]:
        seen: list[int] = []
        for expense in await self._repository.list_expenses():
            euros_cents = expense.amount_cents
            if euros_cents not in seen:
                seen.append(euros_cents)
            if len(seen) >= limit:
                break
        return seen

    async def home(
        self,
        *,
        now: datetime | None = None,
        year: int | None = None,
        month: int | None = None,
    ) -> HomeSnapshot:
        moment = now or datetime.now(timezone.utc)
        settings = await self._repository.get_settings()
        local = moment.astimezone(self._tz)
        tonight = default_entry_date(NIGHT, moment, self._tz)
        view_year = local.year if year is None else year
        view_month = local.month if month is None else month
        expenses = await self._repository.list_expenses()
        categories = await self._repository.list_categories()
        night_limit, using_plan = await self._night_limit(tonight, settings)
        night_spent = _sum_night(expenses, tonight, categories)
        month_spent = _sum_month(expenses, view_year, view_month)
        return HomeSnapshot(
            tonight=tonight,
            night=Progress(
                spent_cents=night_spent,
                limit_cents=night_limit,
                level=limit_level(night_spent, night_limit),
            ),
            month_year=view_year,
            month=view_month,
            month_progress=Progress(
                spent_cents=month_spent,
                limit_cents=settings.month_limit_cents,
                level=limit_level(month_spent, settings.month_limit_cents),
            ),
            night_end=None,
            using_plan=using_plan,
        )

    async def night_progress(self, night: date) -> Progress:
        settings = await self._repository.get_settings()
        expenses = await self._repository.list_expenses()
        categories = await self._repository.list_categories()
        limit, _using_plan = await self._night_limit(night, settings)
        spent = _sum_night(expenses, night, categories)
        return Progress(spent_cents=spent, limit_cents=limit, level=limit_level(spent, limit))

    async def save_settings(self, settings: Settings) -> None:
        _check_stored_limit(settings.night_limit_cents, "Night limit")
        _check_stored_limit(settings.month_limit_cents, "Month limit")
        stamped = replace(settings, updated_at=utc_now_iso())
        await self._repository.save_settings(stamped)

    async def set_night_plan(self, night: date, raw_amount: str) -> None:
        """Set or clear one night's limit. A blank amount clears the plan."""

        limit = parse_limit_to_cents(raw_amount)
        if limit is None:
            await self._repository.delete_night_plan(night)
            return
        await self._repository.upsert_night_plan(
            NightPlan(night=night, limit_cents=limit, id=f"plan-{night.isoformat()}", updated_at=utc_now_iso())
        )

    async def add_category(
        self,
        *,
        name: str,
        emoji: str,
        color: str,
        kind: str | None = None,
        month_limit_cents: int | None = None,
    ) -> SpendingCategory:
        categories = await self._repository.list_categories()
        self._require_unique_name(categories, name, ignore_id=None)
        position = max((category.position for category in categories), default=-1) + 1
        created = new_category(
            name=name,
            emoji=emoji,
            color=color,
            position=position,
            kind=kind,
            month_limit_cents=month_limit_cents,
        )
        await self._repository.replace_categories([*categories, created])
        return created

    async def update_category(
        self,
        category_id: str,
        *,
        name: str,
        emoji: str,
        color: str,
        kind: str | None = None,
        month_limit_cents: int | None | object = ...,
    ) -> SpendingCategory:
        categories = await self._repository.list_categories()
        current = self._find_category(categories, category_id)
        self._require_unique_name(categories, name, ignore_id=category_id)
        limit = current.month_limit_cents if month_limit_cents is ... else month_limit_cents
        updated = new_category(
            name=name,
            emoji=emoji,
            color=color,
            position=current.position,
            category_id=current.id,
            kind=current.kind if kind is None else kind,
            archived=current.archived,
            month_limit_cents=limit if isinstance(limit, int) or limit is None else None,
        )
        await self._repository.replace_categories(
            [updated if category.id == category_id else category for category in categories]
        )
        return updated

    async def move_category(self, category_id: str, direction: int) -> None:
        categories = await self._repository.list_categories()
        active = [category for category in categories if not category.archived]
        archived = [category for category in categories if category.archived]
        index = next((i for i, category in enumerate(active) if category.id == category_id), None)
        if index is None:
            raise ExpenseError("That category is not in the list.")
        swap = index + direction
        if swap < 0 or swap >= len(active):
            return
        active[index], active[swap] = active[swap], active[index]
        ordered = [
            replace(category, position=position) for position, category in enumerate(active)
        ]
        ordered.extend(
            replace(category, position=len(active) + position)
            for position, category in enumerate(archived)
        )
        await self._repository.replace_categories(ordered)

    async def remove_category(self, category_id: str) -> str:
        """Archive a category that still has rounds. Delete one that doesn't.

        Returns ``"archived"`` or ``"deleted"``.
        """

        categories = await self._repository.list_categories()
        current = self._find_category(categories, category_id)
        used = any(
            expense.category_id == category_id for expense in await self._repository.list_expenses()
        )
        if used:
            archived = replace(current, archived=True)
            await self._repository.replace_categories(
                [archived if category.id == category_id else category for category in categories]
            )
            return "archived"
        await self._repository.replace_categories(
            [category for category in categories if category.id != category_id]
        )
        return "deleted"

    async def restore_category(self, category_id: str) -> None:
        categories = await self._repository.list_categories()
        current = self._find_category(categories, category_id)
        self._require_unique_name(categories, current.name, ignore_id=category_id)
        restored = replace(current, archived=False)
        await self._repository.replace_categories(
            [restored if category.id == category_id else category for category in categories]
        )

    async def list_counter_types(self) -> list[CounterType]:
        return await self._repository.list_counter_types()

    async def add_counter_type(self, *, name: str, emoji: str) -> CounterType:
        types = await self._repository.list_counter_types()
        position = max((item.position for item in types), default=-1) + 1
        created = new_counter_type(name=name, emoji=emoji, position=position)
        await self._repository.replace_counter_types([*types, created])
        return created

    async def remove_counter_type(self, counter_id: str) -> None:
        types = [item for item in await self._repository.list_counter_types() if item.id != counter_id]
        entries = [
            item for item in await self._repository.list_counter_entries() if item.counter_id != counter_id
        ]
        await self._repository.replace_counter_types(types)
        await self._repository.replace_counter_entries(entries)

    async def counters_for(self, night: date) -> list[tuple[CounterType, int]]:
        types = await self._repository.list_counter_types()
        entries = await self._repository.list_counter_entries()
        counts = {entry.counter_id: entry.count for entry in entries if entry.night == night}
        ordered = sorted(types, key=lambda item: (item.position, item.name))
        return [(item, counts.get(item.id, 0)) for item in ordered]

    async def bump_counter(self, counter_id: str, night: date) -> int:
        """Add one tap. Refuses to run until counters are on and consented."""

        settings = await self._repository.get_settings()
        if not settings.counters_consented or not settings.counters_enabled:
            raise ExpenseError("Counters are off.")
        types = await self._repository.list_counter_types()
        if not any(item.id == counter_id for item in types):
            raise ExpenseError("That counter is gone.")
        entries = list(await self._repository.list_counter_entries())
        found = next(
            (item for item in entries if item.counter_id == counter_id and item.night == night),
            None,
        )
        if found is None:
            entries.append(
                CounterEntry(
                    id=str(uuid4()),
                    counter_id=counter_id,
                    night=night,
                    count=1,
                    updated_at=utc_now_iso(),
                )
            )
            count = 1
        else:
            count = found.count + 1
            if count > MAX_COUNTER_COUNT:
                raise ExpenseError("Counter count is too large.")
            entries = [
                replace(item, count=count, updated_at=utc_now_iso()) if item.id == found.id else item
                for item in entries
            ]
        await self._repository.replace_counter_entries(entries)
        return count

    async def consent_counters(self) -> Settings:
        current = await self._repository.get_settings()
        updated = replace(
            current,
            counters_consented=True,
            counters_enabled=True,
            consent_timestamp=utc_now_iso(),
            updated_at=utc_now_iso(),
        )
        await self._repository.save_settings(updated)
        return updated

    async def withdraw_counter_consent(self) -> Settings:
        """GDPR Art. 7/9 withdrawal: hide counters and drop the tallies."""

        current = await self._repository.get_settings()
        updated = replace(
            current,
            counters_consented=False,
            counters_enabled=False,
            consent_timestamp=None,
            updated_at=utc_now_iso(),
        )
        await self._repository.save_settings(updated)
        await self._repository.replace_counter_entries([])
        await self._repository.replace_counter_types([])
        return updated

    async def set_counters_enabled(self, enabled: bool, *, delete_data: bool = False) -> Settings:
        current = await self._repository.get_settings()
        if enabled and not current.counters_consented:
            raise ExpenseError("Counters need a yes first.")
        updated = replace(current, counters_enabled=enabled, updated_at=utc_now_iso())
        await self._repository.save_settings(updated)
        if not enabled and delete_data:
            await self._repository.replace_counter_entries([])
            await self._repository.replace_counter_types([])
        return updated

    async def _warnings_for(
        self,
        expense: Expense,
        *,
        previous: Expense | None,
        settings: Settings,
    ) -> tuple[LimitWarning, ...]:
        expenses = await self._repository.list_expenses()
        warnings: list[LimitWarning] = []

        categories = await self._repository.list_categories()
        night_ids = {category.id for category in categories if category.kind == NIGHT}
        counting = expense.category_id in night_ids
        night_limit, _using_plan = await self._night_limit(expense.night_date, settings)
        before_night = _sum_night(expenses, expense.night_date, categories)
        if (
            previous is not None
            and previous.night_date == expense.night_date
            and previous.category_id in night_ids
        ):
            before_night -= previous.amount_cents
        after_night = before_night + (expense.amount_cents if counting else 0)
        night_cross = limit_crossing(before_night, after_night, night_limit) if counting else None
        if night_cross is not None and night_limit is not None:
            warnings.append(
                LimitWarning(
                    scope="night",
                    crossing=night_cross,
                    spent_cents=after_night,
                    limit_cents=night_limit,
                    night=expense.night_date,
                )
            )

        before_month = _sum_month(expenses, expense.night_date.year, expense.night_date.month)
        if (
            previous is not None
            and previous.night_date.year == expense.night_date.year
            and previous.night_date.month == expense.night_date.month
        ):
            before_month -= previous.amount_cents
        after_month = before_month + expense.amount_cents
        month_cross = limit_crossing(before_month, after_month, settings.month_limit_cents)
        if month_cross is not None and settings.month_limit_cents is not None:
            warnings.append(
                LimitWarning(
                    scope="month",
                    crossing=month_cross,
                    spent_cents=after_month,
                    limit_cents=settings.month_limit_cents,
                    year=expense.night_date.year,
                    month=expense.night_date.month,
                )
            )
        return tuple(warnings)

    async def _night_limit(self, night: date, settings: Settings) -> tuple[int | None, bool]:
        for plan in await self._repository.list_night_plans():
            if plan.night == night:
                return plan.limit_cents, True
        return settings.night_limit_cents, False

    async def _find(self, expense_id: str) -> Expense | None:
        return next(
            (item for item in await self._repository.list_expenses() if item.id == expense_id),
            None,
        )

    def _require_started(self, night: date, tonight: date) -> None:
        if night > tonight:
            raise ExpenseError("That night hasn't started.")

    def _require_category(
        self,
        categories: list[SpendingCategory],
        category_id: str,
        *,
        allow_archived: bool,
    ) -> SpendingCategory:
        category = self._find_category(categories, category_id)
        if category.archived and not allow_archived:
            raise ExpenseError("That category is archived.")
        return category

    def _find_category(
        self,
        categories: list[SpendingCategory],
        category_id: str,
    ) -> SpendingCategory:
        match = next((category for category in categories if category.id == category_id), None)
        if match is None:
            raise ExpenseError("That category is gone.")
        return match

    def _require_unique_name(
        self,
        categories: list[SpendingCategory],
        name: str,
        *,
        ignore_id: str | None,
    ) -> None:
        cleaned = name.strip().casefold()
        for category in categories:
            if category.archived or category.id == ignore_id:
                continue
            if category.name.casefold() == cleaned:
                raise ExpenseError("You already have a category with that name.")


    async def list_recurring(self) -> list[RecurringExpense]:
        return await self._repository.list_recurring()

    async def add_recurring(
        self,
        *,
        name: str,
        amount_cents: int,
        category_id: str,
        note: str = "",
    ) -> RecurringExpense:
        categories = await self._repository.list_categories()
        self._require_category(categories, category_id, allow_archived=False)
        items = await self._repository.list_recurring()
        created = new_recurring_expense(
            name=name,
            amount_cents=amount_cents,
            category_id=category_id,
            note=note,
        )
        await self._repository.replace_recurring([*items, created])
        return created

    async def remove_recurring(self, recurring_id: str) -> None:
        items = [item for item in await self._repository.list_recurring() if item.id != recurring_id]
        await self._repository.replace_recurring(items)

    async def log_recurring(self, recurring_id: str, *, now: datetime | None = None) -> LogResult:
        items = await self._repository.list_recurring()
        match = next((item for item in items if item.id == recurring_id), None)
        if match is None:
            raise ExpenseError("That recurring expense is gone.")
        moment = now or datetime.now(timezone.utc)
        local = moment.astimezone(self._tz)
        key = month_key(local.year, local.month)
        if match.last_logged_month == key:
            raise ExpenseError("That recurring expense is already logged this month.")
        note = match.note or match.name
        result = await self.log(
            category_id=match.category_id,
            amount_cents=match.amount_cents,
            note=note,
            night_date=local.date(),
            now=moment,
        )
        updated = [
            replace(item, last_logged_month=key, updated_at=utc_now_iso()) if item.id == recurring_id else item
            for item in items
        ]
        await self._repository.replace_recurring(updated)
        return result

    async def restore_document(self, document: BudgetDocument) -> None:
        await self._repository.replace_document(document)

    async def export_payload(self) -> dict[str, object]:
        document = BudgetDocument(
            categories=await self._repository.list_categories(),
            expenses=await self._repository.list_expenses(),
            settings=await self._repository.get_settings(),
            night_plans=await self._repository.list_night_plans(),
            counter_types=await self._repository.list_counter_types(),
            counter_entries=await self._repository.list_counter_entries(),
            recurring=await self._repository.list_recurring(),
        )
        return document_payload(document)

    async def wipe_all(self) -> None:
        await self._repository.wipe()


def _sum_night(expenses: list[Expense], night: date, categories: list[SpendingCategory]) -> int:
    night_ids = {category.id for category in categories if category.kind == NIGHT}
    return sum(
        expense.amount_cents
        for expense in expenses
        if expense.night_date == night and expense.category_id in night_ids
    )


def _latest_allowed(moment: datetime, tz: tzinfo) -> date:
    """The latest date a round can count for: today, even before noon."""

    local = moment.astimezone(tz)
    return local.date()


def _sum_month(expenses: list[Expense], year: int, month: int) -> int:
    return sum(
        expense.amount_cents
        for expense in expenses
        if expense.night_date.year == year and expense.night_date.month == month
    )


def _check_stored_limit(cents: int | None, label: str) -> None:
    if cents is None:
        return
    if isinstance(cents, bool) or not isinstance(cents, int) or cents <= 0:
        raise ExpenseError(f"{label} must be greater than zero.")
