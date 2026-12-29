"""Strip control characters and reject values that cannot be stored."""

from __future__ import annotations

import math
import re
import unicodedata

from budget_animal.errors import ExpenseError

_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
_RECORD_ID = re.compile(r"^[A-Za-z0-9._:-]{1,80}$")
MAX_COUNTER_COUNT = 100_000


def sanitize_text(value: str, *, max_length: int, empty_error: str) -> str:
    """Drop control characters, collapse surrounding space, enforce length."""

    if not isinstance(value, str):
        raise ExpenseError(empty_error)
    cleaned = _CONTROL.sub("", value)
    cleaned = "".join(ch for ch in cleaned if unicodedata.category(ch) != "Cc" or ch in "\t")
    cleaned = cleaned.replace("\t", " ").replace("\n", " ").replace("\r", " ")
    cleaned = " ".join(cleaned.split())
    if not cleaned:
        raise ExpenseError(empty_error)
    if len(cleaned) > max_length:
        raise ExpenseError(f"Use {max_length} characters or fewer.")
    return cleaned


def sanitize_optional_text(value: str, *, max_length: int) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ExpenseError("Note must be text.")
    cleaned = _CONTROL.sub("", value)
    cleaned = cleaned.replace("\t", " ").replace("\n", " ").replace("\r", " ")
    cleaned = " ".join(cleaned.split())
    if len(cleaned) > max_length:
        raise ExpenseError(f"Note must be {max_length} characters or fewer.")
    return cleaned


def reject_non_finite(raw: str) -> None:
    folded = raw.strip().casefold().replace("€", "").strip()
    if folded in {"nan", "+nan", "-nan", "inf", "+inf", "-inf", "infinity", "+infinity", "-infinity"}:
        raise ExpenseError("Enter an amount like 12.50.")
    try:
        number = float(folded.replace(",", "."))
    except ValueError:
        return
    if not math.isfinite(number):
        raise ExpenseError("Enter an amount like 12.50.")


def validate_record_id(value: object, *, empty_error: str = "Record id is missing.") -> str:
    """Keep stored ids short and free of path or control characters."""

    if not isinstance(value, str):
        raise ExpenseError(empty_error)
    cleaned = value.strip()
    if not cleaned:
        raise ExpenseError(empty_error)
    if _RECORD_ID.fullmatch(cleaned) is None:
        raise ExpenseError("Record id is invalid.")
    return cleaned


def csv_safe_cell(value: object) -> str:
    """Prefix spreadsheet formula starters so a CSV cannot execute on open."""

    text = "" if value is None else str(value)
    if text[:1] in _FORMULA_PREFIXES or text.startswith(("\t", "\r")):
        return "'" + text
    return text
