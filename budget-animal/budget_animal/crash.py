"""Local crash log. Amounts, notes, PINs, keys, and tokens are stripped."""

from __future__ import annotations

import traceback
from datetime import datetime, timezone
from pathlib import Path

from budget_animal.paths import crash_log_path
from budget_animal.safe_log import _scrub, safe_error
from budget_animal.storage import atomic_write_bytes, restrict_file

MAX_CRASH_BYTES = 64_000


def record_crash(store_path: Path, exc: BaseException) -> None:
    """Append a redacted traceback beside the store. Never raises."""

    try:
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        body = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        text = _scrub(f"{stamp} {type(exc).__name__}\n{body}\n")
        path = crash_log_path(store_path)
        previous = b""
        if path.exists():
            previous = path.read_bytes()[-MAX_CRASH_BYTES:]
        blob = previous + text.encode("utf-8", errors="replace")
        atomic_write_bytes(path, blob[-MAX_CRASH_BYTES:])
        restrict_file(path)
        safe_error(f"Recorded a local crash: {type(exc).__name__}")
    except Exception:
        return
