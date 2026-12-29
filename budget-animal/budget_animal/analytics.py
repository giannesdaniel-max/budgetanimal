"""Opt-in, on-device usage counts. Nothing is sent unless the person turns this on.

Events never include amounts, notes, category names, PINs, or file paths.
The default is off. Turning it off deletes the local tally.
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from budget_animal.paths import usage_log_path
from budget_animal.storage import atomic_write_bytes

ALLOWED_EVENTS = frozenset(
    {
        "app_open",
        "onboarding_done",
        "expense_logged",
        "recap_opened",
        "share_card",
        "feedback_opened",
    }
)
MAX_EVENTS = 200


def record_event(store_path: Path, name: str, *, enabled: bool) -> None:
    """Append one coarse event when analytics are opted in."""

    if not enabled or name not in ALLOWED_EVENTS:
        return
    path = usage_log_path(store_path)
    events = _load(path)
    events.append({"name": name, "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
    if len(events) > MAX_EVENTS:
        events = events[-MAX_EVENTS:]
    blob = json.dumps({"events": events}, indent=2) + "\n"
    atomic_write_bytes(path, blob.encode("utf-8"))


def usage_summary(store_path: Path) -> str:
    """A short count of opted-in events. Safe to paste into a bug report."""

    counts = Counter(item["name"] for item in _load(usage_log_path(store_path)))
    if not counts:
        return ""
    lines = [f"{name}: {counts[name]}" for name in sorted(counts)]
    return "\n".join(lines)


def clear_usage(store_path: Path) -> None:
    path = usage_log_path(store_path)
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass


def _load(path: Path) -> list[dict[str, str]]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    raw = payload.get("events") if isinstance(payload, dict) else None
    if not isinstance(raw, list):
        return []
    events: list[dict[str, str]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", ""))
        stamp = str(item.get("at", ""))
        if name in ALLOWED_EVENTS and stamp:
            events.append({"name": name, "at": stamp})
    return events
