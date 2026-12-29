"""Integer money helpers: rounding, splits, limits, and display formatting.

Amounts stay in minor units (cents for euro, yen for yen). Display can follow
English or Greek grouping, and a few common currencies, without converting.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from budget_animal.errors import ExpenseError
from budget_animal.limits import LimitLevel, limit_level

# ISO code -> (minor-unit digits, English symbol, Greek-style suffix or None)
_CURRENCIES: dict[str, tuple[int, str, str | None]] = {
    "EUR": (2, "€", "€"),
    "USD": (2, "$", "$"),
    "GBP": (2, "£", "£"),
    "CHF": (2, "CHF ", "CHF"),
    "JPY": (0, "¥", "¥"),
    "SEK": (2, "kr ", "kr"),
    "PLN": (2, "zł ", "zł"),
}


def currency_decimals(currency: str) -> int:
    spec = _CURRENCIES.get(currency.upper())
    if spec is None:
        raise ExpenseError("That currency is not supported.")
    return spec[0]


def round_half_up(value: Decimal | str | int | float, places: int = 0) -> Decimal:
    """Round with half away from zero, the usual cash rounding."""

    if places < 0:
        raise ExpenseError("Decimal places cannot be negative.")
    try:
        number = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ExpenseError("Enter an amount like 12.50.") from exc
    if not number.is_finite():
        raise ExpenseError("Enter an amount like 12.50.")
    quant = Decimal("1") if places == 0 else Decimal("1").scaleb(-places)
    return number.quantize(quant, rounding=ROUND_HALF_UP)


def major_to_minor(amount: Decimal | str | int | float, currency: str = "EUR") -> int:
    """Convert a major-unit amount to integer minor units, half-up."""

    decimals = currency_decimals(currency)
    rounded = round_half_up(amount, decimals)
    scale = 10**decimals
    minor = int(rounded * scale)
    return minor


def split_minor(total_cents: int, parts: int) -> list[int]:
    """Split cents so the shares add back to the total. Remainder goes first."""

    if isinstance(total_cents, bool) or not isinstance(total_cents, int):
        raise ExpenseError("Amount must be a whole number of cents.")
    if isinstance(parts, bool) or not isinstance(parts, int) or parts <= 0:
        raise ExpenseError("Split into at least one part.")
    if total_cents < 0:
        raise ExpenseError("Amount must be greater than zero.")
    base, remainder = divmod(total_cents, parts)
    return [base + (1 if index < remainder else 0) for index in range(parts)]


def percent_of(part_cents: int, whole_cents: int) -> int:
    """Nearest whole percent. Zero when the whole is empty."""

    if whole_cents <= 0 or part_cents <= 0:
        return 0
    return int(round_half_up(Decimal(part_cents) * Decimal(100) / Decimal(whole_cents), 0))


def limit_progress_cents(spent_cents: int, limit_cents: int | None) -> tuple[LimitLevel, int | None]:
    """Band plus remaining cents. Remaining is negative when the limit is passed."""

    level = limit_level(spent_cents, limit_cents)
    if limit_cents is None or limit_cents <= 0:
        return level, None
    return level, limit_cents - spent_cents


def format_money(minor: int, *, currency: str = "EUR", language: str = "en") -> str:
    """Format minor units for display. Does not convert between currencies.

    English: ``€10.50``, ``$1,234.50``, ``¥1200``.
    Greek: ``10,50 €``, ``1.234,50 €``. Whole euro amounts still keep the
    currency mark; unlike ``format_eur``, decimals stay when the caller asks
    for a currency display rather than a chip price.
    """

    if isinstance(minor, bool) or not isinstance(minor, int):
        raise ExpenseError("Amount must be a whole number of cents.")
    code = currency.upper()
    spec = _CURRENCIES.get(code)
    if spec is None:
        raise ExpenseError("That currency is not supported.")
    decimals, english_symbol, greek_symbol = spec
    sign = "-" if minor < 0 else ""
    value = abs(minor)
    scale = 10**decimals
    major, remainder = divmod(value, scale)
    grouped_en = f"{major:,}"
    grouped_el = f"{major:,}".replace(",", ".")
    if decimals == 0:
        body_en = grouped_en
        body_el = grouped_el
    else:
        frac = f"{remainder:0{decimals}d}"
        body_en = f"{grouped_en}.{frac}"
        body_el = f"{grouped_el},{frac}"
    if language == "el":
        mark = greek_symbol or code
        if mark in {"€", "$", "£", "¥"}:
            return f"{sign}{body_el} {mark}"
        return f"{sign}{body_el} {mark}"
    return f"{sign}{english_symbol}{body_en}"


def format_eur_locale(cents: int, language: str = "en") -> str:
    """Euro display that follows the screen language."""

    return format_money(cents, currency="EUR", language=language)
