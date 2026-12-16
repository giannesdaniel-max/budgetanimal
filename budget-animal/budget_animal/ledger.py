"""Use cases the screens call. Storage stays behind :class:`BudgetRepository`."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, datetime, time, timezone, tzinfo

from budget_animal.limits import LimitCrossing, LimitLevel, limit_crossing, limit_level
from budget_animal.models import (
    Expense,
    ExpenseError,
    NightPlan,
    Settings,
    SpendingCategory,
    new_category,
    new_expense,
    night_date_for,
    parse_limit_to_cents,
)
from budget_animal.repository import BudgetRepository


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
    night_end: time
    using_plan: bool


class Ledger:
    def __init__(self, repository: BudgetRepository, tz: tzinfo | None = None) -> None:
        self._repository = repository
        self._tz = tz or datetime.now().astimezone().tzinfo or timezone.utc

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
        self._require_category(categories, category_id, allow_archived=False)
        moment = now or datetime.now(timezone.utc)
        when = created_at or moment
        tonight = night_date_for(moment, settings.night_end, self._tz)
        evening = night_date if night_date is not None else night_date_for(when, settings.night_end, self._tz)
        self._require_started(evening, tonight)

        expense = new_expense(
            amount_cents=amount_cents,
            category_id=category_id,
            note=note,
            created_at=when,
            night_date=evening,
            night_end=settings.night_end,
            tz=self._tz,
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
            raise ExpenseError("That round is no longer saved.")
        categories = await self._repository.list_categories()
        self._require_category(
            categories,
            category_id,
            allow_archived=category_id == existing.category_id,
        )
        settings = await self._repository.get_settings()
        moment = now or datetime.now(timezone.utc)
        tonight = night_date_for(moment, settings.night_end, self._tz)
        self._require_started(night_date, tonight)
        updated = new_expense(
            amount_cents=amount_cents,
            category_id=category_id,
            note=note,
            created_at=existing.created_at,
            night_date=night_date,
            expense_id=existing.id,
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

    async def home(self, *, now: datetime | None = None) -> HomeSnapshot:
        moment = now or datetime.now(timezone.utc)
        settings = await self._repository.get_settings()
        tonight = night_date_for(moment, settings.night_end, self._tz)
        expenses = await self._repository.list_expenses()
        night_limit, using_plan = await self._night_limit(tonight, settings)
        night_spent = _sum_night(expenses, tonight)
        month_spent = _sum_month(expenses, tonight.year, tonight.month)
        return HomeSnapshot(
            tonight=tonight,
            night=Progress(
                spent_cents=night_spent,
                limit_cents=night_limit,
                level=limit_level(night_spent, night_limit),
            ),
            month_year=tonight.year,
            month=tonight.month,
            month_progress=Progress(
                spent_cents=month_spent,
                limit_cents=settings.month_limit_cents,
                level=limit_level(month_spent, settings.month_limit_cents),
            ),
            night_end=settings.night_end,
            using_plan=using_plan,
        )

    async def night_progress(self, night: date) -> Progress:
        settings = await self._repository.get_settings()
        expenses = await self._repository.list_expenses()
        limit, _using_plan = await self._night_limit(night, settings)
        spent = _sum_night(expenses, night)
        return Progress(spent_cents=spent, limit_cents=limit, level=limit_level(spent, limit))

    async def save_settings(self, settings: Settings) -> None:
        _check_stored_limit(settings.night_limit_cents, "Night limit")
        _check_stored_limit(settings.month_limit_cents, "Month limit")
        await self._repository.save_settings(settings)

    async def set_night_plan(self, night: date, raw_amount: str) -> None:
        """Set or clear one night's limit. A blank amount clears the plan."""

        limit = parse_limit_to_cents(raw_amount)
        if limit is None:
            await self._repository.delete_night_plan(night)
            return
        await self._repository.upsert_night_plan(NightPlan(night=night, limit_cents=limit))

    async def add_category(self, *, name: str, emoji: str, color: str) -> SpendingCategory:
        categories = await self._repository.list_categories()
        self._require_unique_name(categories, name, ignore_id=None)
        position = max((category.position for category in categories), default=-1) + 1
        created = new_category(name=name, emoji=emoji, color=color, position=position)
        await self._repository.replace_categories([*categories, created])
        return created

    async def update_category(
        self,
        category_id: str,
        *,
        name: str,
        emoji: str,
        color: str,
    ) -> SpendingCategory:
        categories = await self._repository.list_categories()
        current = self._find_category(categories, category_id)
        self._require_unique_name(categories, name, ignore_id=category_id)
        updated = new_category(
            name=name,
            emoji=emoji,
            color=color,
            position=current.position,
            category_id=current.id,
            archived=current.archived,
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

    async def _warnings_for(
        self,
        expense: Expense,
        *,
        previous: Expense | None,
        settings: Settings,
    ) -> tuple[LimitWarning, ...]:
        expenses = await self._repository.list_expenses()
        warnings: list[LimitWarning] = []

        night_limit, _using_plan = await self._night_limit(expense.night_date, settings)
        before_night = _sum_night(expenses, expense.night_date)
        if previous is not None and previous.night_date == expense.night_date:
            before_night -= previous.amount_cents
        after_night = before_night + expense.amount_cents
        night_cross = limit_crossing(before_night, after_night, night_limit)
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


def _sum_night(expenses: list[Expense], night: date) -> int:
    return sum(expense.amount_cents for expense in expenses if expense.night_date == night)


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
