"""JSON store that also pushes to Supabase after a successful local write."""

from __future__ import annotations

from budget_animal.cloud import CloudClient, CloudError
from budget_animal.cloud_sync import push_local
from budget_animal.models import (
    CounterEntry,
    CounterType,
    Expense,
    NightPlan,
    RecurringExpense,
    Settings,
    SpendingCategory,
)
from budget_animal.repository import BudgetDocument, JsonFileBudgetRepository
from budget_animal.safe_log import safe_warning


class SyncingBudgetRepository:
    def __init__(self, local: JsonFileBudgetRepository, client: CloudClient) -> None:
        self._local = local
        self._client = client
        self.sync_notice: str | None = None

    @property
    def recovery_notice(self) -> str | None:
        return self._local.recovery_notice

    @property
    def path(self):
        return self._local.path

    async def list_categories(self) -> list[SpendingCategory]:
        return await self._local.list_categories()

    async def replace_categories(self, categories: list[SpendingCategory]) -> None:
        await self._local.replace_categories(categories)
        await self._push()

    async def list_expenses(self) -> list[Expense]:
        return await self._local.list_expenses()

    async def add_expense(self, expense: Expense) -> None:
        await self._local.add_expense(expense)
        await self._push()

    async def update_expense(self, expense: Expense) -> None:
        await self._local.update_expense(expense)
        await self._push()

    async def delete_expense(self, expense_id: str) -> bool:
        removed = await self._local.delete_expense(expense_id)
        if removed:
            await self._push()
        return removed

    async def get_settings(self) -> Settings:
        return await self._local.get_settings()

    async def save_settings(self, settings: Settings) -> None:
        await self._local.save_settings(settings)
        await self._push()

    async def list_night_plans(self) -> list[NightPlan]:
        return await self._local.list_night_plans()

    async def upsert_night_plan(self, plan: NightPlan) -> None:
        await self._local.upsert_night_plan(plan)
        await self._push()

    async def delete_night_plan(self, night) -> bool:
        removed = await self._local.delete_night_plan(night)
        if removed:
            await self._push()
        return removed

    async def list_counter_types(self) -> list[CounterType]:
        return await self._local.list_counter_types()

    async def replace_counter_types(self, counter_types: list[CounterType]) -> None:
        await self._local.replace_counter_types(counter_types)
        await self._push()

    async def list_counter_entries(self) -> list[CounterEntry]:
        return await self._local.list_counter_entries()

    async def replace_counter_entries(self, entries: list[CounterEntry]) -> None:
        await self._local.replace_counter_entries(entries)
        await self._push()

    async def list_recurring(self) -> list[RecurringExpense]:
        return await self._local.list_recurring()

    async def replace_recurring(self, recurring: list[RecurringExpense]) -> None:
        await self._local.replace_recurring(recurring)
        await self._push()

    async def replace_document(self, document: BudgetDocument) -> None:
        await self._local.replace_document(document)
        await self._push()

    async def wipe(self) -> None:
        try:
            self._client.delete_remote_document()
        except CloudError:
            safe_warning("Could not delete the cloud copy.")
        await self._local.wipe()

    async def _push(self) -> None:
        try:
            await push_local(self._local, self._client)
            self.sync_notice = None
        except CloudError:
            self.sync_notice = "Saved on this device. Cloud sync failed."
            safe_warning("Cloud sync failed after a local save.")
