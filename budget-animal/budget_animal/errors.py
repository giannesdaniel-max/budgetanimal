"""Shared domain errors. Kept separate so storage helpers can raise them."""


class ExpenseError(ValueError):
    """A draft cannot be saved."""
