"""Location of the on-computer expense file.

The phone preview runs its Python here, so this file is on the computer even
when the UI is open in the Flet app. ``BUDGET_ANIMAL_STORE`` overrides it.

A hosted web session must not share that default file. Each browser keeps a
device id and gets its own directory under ``web/``.
"""

from __future__ import annotations

import os
import re
import secrets
from pathlib import Path

_DEVICE_ID = re.compile(r"^[a-f0-9]{32}$")
DEVICE_PREF_KEY = "budget_animal.device_id"


def default_store_path() -> Path:
    override = os.environ.get("BUDGET_ANIMAL_STORE", "").strip()
    if override:
        return Path(override).expanduser()
    xdg = os.environ.get("XDG_DATA_HOME", "").strip()
    base = Path(xdg).expanduser() if xdg else Path.home() / ".local" / "share"
    return base / "budget-animal" / "expenses.json"


def data_root() -> Path:
    return default_store_path().parent


def ui_prefs_path(store_path: Path) -> Path:
    return Path(store_path).with_name(Path(store_path).name + ".ui.json")


def new_device_id() -> str:
    return secrets.token_hex(16)


def normalize_device_id(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip().lower()
    if _DEVICE_ID.fullmatch(cleaned) is None:
        return None
    return cleaned


def web_store_path(device_id: str) -> Path:
    cleaned = normalize_device_id(device_id)
    if cleaned is None:
        raise ValueError("Device id is invalid.")
    return data_root() / "web" / cleaned / "expenses.json"


def crash_log_path(store_path: Path) -> Path:
    return Path(store_path).with_name(Path(store_path).name + ".crash.log")


def cloud_session_path(store_path: Path) -> Path:
    return Path(store_path).with_name(Path(store_path).name + ".cloud.json")


def exports_dir(store_path: Path) -> Path:
    return Path(store_path).parent / "exports"


def cards_dir(store_path: Path) -> Path:
    return Path(store_path).parent / "cards"
