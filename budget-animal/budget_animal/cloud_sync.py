"""Keep the local JSON store and the optional cloud copy in step."""

from __future__ import annotations

from budget_animal.cloud import CloudClient, CloudError
from budget_animal.repository import BudgetDocument, JsonFileBudgetRepository, document_payload


def document_is_blank(document: BudgetDocument) -> bool:
    return (
        not document.expenses
        and not document.night_plans
        and not document.counter_types
        and not document.counter_entries
        and not document.recurring
    )


async def snapshot(repo: JsonFileBudgetRepository) -> BudgetDocument:
    await repo.list_expenses()
    if repo._document is None:
        raise CloudError("The local store is not loaded.")
    return repo._document


async def push_local(repo: JsonFileBudgetRepository, client: CloudClient) -> None:
    client.push_document(await snapshot(repo))


async def pull_or_seed(repo: JsonFileBudgetRepository, client: CloudClient) -> str:
    """Load the cloud copy when it has data. Otherwise upload the local store.

    Returns ``pulled``, ``pushed``, or ``empty``.
    """

    remote = client.fetch_document()
    local = await snapshot(repo)
    if remote is not None and not document_is_blank(remote):
        if document_payload(remote) != document_payload(local):
            await repo.replace_document(remote)
        return "pulled"
    if not document_is_blank(local):
        client.push_document(local)
        return "pushed"
    return "empty"
