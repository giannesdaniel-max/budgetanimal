"""Windows Start Menu shortcut assets and launch identity."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image

from budget_animal.windows_launch import (
    APP_DISPLAY_NAME,
    APP_USER_MODEL_ID,
    icon_path,
    pythonw_executable,
    windows_taskbar_env,
)

ROOT = Path(__file__).resolve().parents[1]
ICO_SIZES = {(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)}


def test_windows_ico_is_built_from_existing_png():
    source = Image.open(ROOT / "assets" / "icon.png").convert("RGBA")
    ico = Image.open(ROOT / "assets" / "budget_animal.ico")
    assert ico.format == "ICO"
    assert set(ico.ico.sizes()) == ICO_SIZES
    frame = ico.ico.getimage((256, 256)).convert("RGBA")
    expected = source.resize((256, 256), Image.Resampling.LANCZOS)
    assert frame.size == expected.size
    assert list(frame.get_flattened_data()) == list(expected.get_flattened_data())


def test_build_windows_icon_script_writes_multisize_ico(tmp_path: Path):
    destination = tmp_path / "budget_animal.ico"
    script = ROOT / "scripts" / "build_windows_icon.py"
    result = subprocess.run(
        [sys.executable, str(script), "--out", str(destination)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    ico = Image.open(destination)
    assert ico.format == "ICO"
    assert set(ico.ico.sizes()) == ICO_SIZES


def test_install_shortcut_script_is_ascii_and_matches_studytracker_flow():
    script = (ROOT / "scripts" / "install_shortcut.ps1").read_bytes()
    script.decode("ascii")
    text = script.decode("ascii")
    assert "Budget Animal.lnk" in text
    assert r".venv\Scripts\pythonw.exe" in text
    assert "budget_animal.ico" in text
    assert APP_USER_MODEL_ID in text
    assert "Pin to taskbar" in text
    assert "ie4uinit.exe" in text
    assert "[switch]$Desktop" in text
    assert "System.AppUserModel.ID" in text


def test_windows_taskbar_env_matches_shortcut_identity(tmp_path: Path):
    ico = tmp_path / "assets" / "budget_animal.ico"
    ico.parent.mkdir()
    ico.write_bytes((ROOT / "assets" / "budget_animal.ico").read_bytes())
    (tmp_path / "main.py").write_text("# entry\n", encoding="utf-8")
    pythonw = tmp_path / "pythonw.exe"
    pythonw.write_bytes(b"")
    env = windows_taskbar_env(root=tmp_path, executable=str(pythonw))
    assert env["FLET_APP_USER_MODEL_ID"] == APP_USER_MODEL_ID
    assert env["FLET_APP_RELAUNCH_DISPLAY_NAME"] == APP_DISPLAY_NAME
    assert env["FLET_APP_RELAUNCH_COMMAND"] == f'"{pythonw}" "{tmp_path / "main.py"}"'
    assert env["FLET_APP_RELAUNCH_ICON"] == f"{ico},0"
    assert icon_path(tmp_path) == ico


def test_pythonw_is_preferred_when_python_exe_is_running(tmp_path: Path):
    python = tmp_path / "python.exe"
    pythonw = tmp_path / "pythonw.exe"
    python.write_bytes(b"")
    pythonw.write_bytes(b"")
    assert pythonw_executable(str(python)) == pythonw


def test_readme_documents_windows_pin_and_git_pull():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert r"scripts\install_shortcut.ps1" in readme
    assert "Pin to taskbar" in readme
    assert "git pull" in readme
