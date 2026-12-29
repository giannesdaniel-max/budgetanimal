"""Location of the on-computer expense file.

The phone preview runs its Python here, so this file is on the computer even
when the UI is open in the Flet app. ``BUDGET_ANIMAL_STORE`` overrides it.
"""

from __future__ import annotations

import os
from pathlib import Path


def default_store_path() -> Path:
    override = os.environ.get("BUDGET_ANIMAL_STORE", "").strip()
    if override:
        return Path(override).expanduser()
    xdg = os.environ.get("XDG_DATA_HOME", "").strip()
    base = Path(xdg).expanduser() if xdg else Path.home() / ".local" / "share"
    return base / "budget-animal" / "expenses.json"


def ui_prefs_path(store_path: Path) -> Path:
    return Path(store_path).with_name(Path(store_path).name + ".ui.json")


def usage_log_path(store_path: Path) -> Path:
    return Path(store_path).with_name(Path(store_path).name + ".usage.json")
