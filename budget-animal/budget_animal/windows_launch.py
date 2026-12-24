"""Windows taskbar identity for a source checkout launched with pythonw.exe.

Flet's desktop window belongs to flet.exe. Setting the same AppUserModelID on
that window and on the Start Menu shortcut is what lets Windows treat Budget
Animal as its own taskbar app.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_USER_MODEL_ID = "BudgetAnimal.SpendingLog"
APP_DISPLAY_NAME = "Budget Animal"


def app_root() -> Path:
    return Path(__file__).resolve().parent.parent


def icon_path(root: Path | None = None) -> Path:
    return (root or app_root()) / "assets" / "budget_animal.ico"


def pythonw_executable(executable: str | None = None) -> Path:
    current = Path(executable or sys.executable)
    if current.name.lower() == "python.exe":
        candidate = current.with_name("pythonw.exe")
        if candidate.is_file():
            return candidate
    return current


def windows_taskbar_env(
    root: Path | None = None,
    executable: str | None = None,
) -> dict[str, str]:
    root = root or app_root()
    pythonw = pythonw_executable(executable)
    main_py = root / "main.py"
    env = {
        "FLET_APP_USER_MODEL_ID": APP_USER_MODEL_ID,
        "FLET_APP_RELAUNCH_COMMAND": f'"{pythonw}" "{main_py}"',
        "FLET_APP_RELAUNCH_DISPLAY_NAME": APP_DISPLAY_NAME,
    }
    ico = icon_path(root)
    if ico.is_file():
        env["FLET_APP_RELAUNCH_ICON"] = f"{ico},0"
    return env


def prepare_windows_taskbar() -> None:
    """Publish the shortcut AppUserModelID to the Flet desktop client."""
    if sys.platform != "win32":
        return
    for key, value in windows_taskbar_env().items():
        os.environ.setdefault(key, value)
