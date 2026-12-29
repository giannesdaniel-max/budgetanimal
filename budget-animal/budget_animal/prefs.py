"""UI preferences that live beside the expense file: language, theme, analytics."""

from __future__ import annotations

import json
import locale
import os
from pathlib import Path

from budget_animal.paths import ui_prefs_path
from budget_animal.storage import atomic_write_bytes
from budget_animal.theme import LIGHT, resolve_mode

DEFAULT_LANGUAGE = "en"
DEFAULT_MODE = LIGHT
SUPPORTED_LANGUAGES = ("en", "el")


def language_from_tag(tag: object) -> str | None:
    """Map a locale tag to a supported UI language. Unknown tags return None."""

    cleaned = str(tag or "").strip().replace("_", "-")
    if not cleaned or cleaned.upper() in {"C", "POSIX"}:
        return None
    primary = cleaned.split("-", 1)[0].split(".", 1)[0].lower()
    if primary == "el":
        return "el"
    if primary:
        return DEFAULT_LANGUAGE
    return None


def detect_device_language(*tags: object, use_os: bool = True) -> str:
    """English unless a provided locale tag is Greek.

    On the web build, pass ``use_os=False`` so the server locale is ignored.
    """

    for tag in tags:
        language = language_from_tag(tag)
        if language is not None:
            return language
    if not use_os:
        return DEFAULT_LANGUAGE
    env_tags = [os.environ.get(key, "") for key in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")]
    for tag in env_tags:
        language = language_from_tag(tag)
        if language is not None:
            return language
    try:
        system = locale.getlocale()[0] or ""
    except Exception:
        system = ""
    return language_from_tag(system) or DEFAULT_LANGUAGE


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
