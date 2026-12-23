"""First-launch onboarding rules. Existing stores skip straight to Home."""

from __future__ import annotations

from budget_animal.models import Expense, Settings

DEFAULT_MONTH_LIMIT_CENTS = 30_000
DEFAULT_NIGHT_LIMIT_CENTS = 5_000


def should_show_onboarding(settings: Settings, expenses: list[Expense]) -> bool:
    """Show onboarding only on a fresh store that has never finished it."""

    if settings.onboarding_completed:
        return False
    if expenses:
        return False
    return True
