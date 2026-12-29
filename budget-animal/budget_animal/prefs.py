"""UI preferences that live beside the expense file: language, theme, analytics."""

from __future__ import annotations

import json
from pathlib import Path

from budget_animal.paths import ui_prefs_path
from budget_animal.storage import atomic_write_bytes
from budget_animal.theme import LIGHT, resolve_mode

DEFAULT_LANGUAGE = "en"
DEFAULT_MODE = LIGHT


def load_ui_prefs(store_path: Path) -> dict[str, str]:
    path = ui_prefs_path(store_path)
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        payload = {}
    if not isinstance(payload, dict):
        payload = {}
    language = str(payload.get("language", DEFAULT_LANGUAGE))
    if language not in {"en", "el"}:
        language = DEFAULT_LANGUAGE
    mode = resolve_mode(payload.get("theme", DEFAULT_MODE))
    analytics = "on" if str(payload.get("analytics", "off")).strip().lower() == "on" else "off"
    return {"language": language, "theme": mode, "analytics": analytics}


def save_ui_prefs(store_path: Path, **changes: str) -> dict[str, str]:
    current = load_ui_prefs(store_path)
    if "language" in changes and changes["language"] in {"en", "el"}:
        current["language"] = changes["language"]
    if "theme" in changes:
        current["theme"] = resolve_mode(changes["theme"])
    if "analytics" in changes:
        current["analytics"] = "on" if str(changes["analytics"]).strip().lower() == "on" else "off"
    path = ui_prefs_path(store_path)
    blob = json.dumps(current, indent=2) + "\n"
    atomic_write_bytes(path, blob.encode("utf-8"))
    return current


def analytics_enabled(store_path: Path) -> bool:
    return load_ui_prefs(store_path)["analytics"] == "on"
