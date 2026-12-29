"""First-launch onboarding rules. Existing stores skip straight to Home."""

from __future__ import annotations

from budget_animal.models import Expense, Settings

DEFAULT_MONTH_LIMIT_CENTS = 30_000
DEFAULT_NIGHT_LIMIT_CENTS = 5_000

# Language, then skippable limits, then the first logged expense.
ONBOARDING_LANGUAGE = 1
ONBOARDING_LIMITS = 2
ONBOARDING_FIRST_EXPENSE = 3
ONBOARDING_LAST_STEP = ONBOARDING_FIRST_EXPENSE


def should_show_onboarding(settings: Settings, expenses: list[Expense]) -> bool:
    """Show onboarding only on a fresh store that has never finished it."""

    if settings.onboarding_completed:
        return False
    if expenses:
        return False
    return True


def clamp_onboarding_step(step: int) -> int:
    if step < ONBOARDING_LANGUAGE:
        return ONBOARDING_LANGUAGE
    if step > ONBOARDING_LAST_STEP:
        return ONBOARDING_LAST_STEP
    return step
