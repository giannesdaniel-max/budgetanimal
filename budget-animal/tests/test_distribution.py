"""Multi-platform packaging, graphic assets, icon builder, and platform-neutral copy."""

from __future__ import annotations

import subprocess
import sys
import tomllib
from pathlib import Path

from PIL import Image

from budget_animal.comments import EL_COMMENTS, EN_COMMENTS
from budget_animal.i18n import STRINGS

ROOT = Path(__file__).resolve().parents[1]


def test_pyproject_has_android_web_and_desktop_sections():
    payload = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    flet = payload["tool"]["flet"]
    assert "android" in flet
    assert "web" in flet
    assert "windows" in flet
    assert "macos" in flet
    assert "linux" in flet
    assert flet["android"]["target_sdk_version"] >= 35
    assert flet["android"]["bundle_id"] == "com.budgetanimal.app"
    assert flet["android"]["adaptive_icon_background"] == "#0B0F14"
    assert flet["web"]["title"] == "Budget Animal"
    assert flet["web"]["theme_color"] == "#7CFFB2"
    assert flet["web"]["background_color"] == "#0B0F14"


def test_play_and_adaptive_assets_have_required_sizes():
    play = Image.open(ROOT / "assets" / "icon_play_512.png")
    adaptive = Image.open(ROOT / "assets" / "icon_adaptive_foreground.png")
    feature = Image.open(ROOT / "assets" / "play_feature_graphic.png")
    favicon = Image.open(ROOT / "assets" / "favicon.png")
    assert play.size == (512, 512)
    assert adaptive.size == (1024, 1024)
    assert adaptive.mode == "RGBA"
    assert feature.size == (1024, 500)
    assert feature.mode == "RGB"
    assert favicon.size == (64, 64)


def test_build_icons_script_writes_platform_assets(tmp_path: Path):
    master = tmp_path / "master.png"
    Image.new("RGB", (1024, 1024), (11, 15, 20)).save(master)
    out = tmp_path / "out"
    script = ROOT / "scripts" / "build_icons.py"
    result = subprocess.run(
        [sys.executable, str(script), str(master), "--out", str(out)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    apple = Image.open(out / "icon.png")
    play = Image.open(out / "icon_play_512.png")
    adaptive = Image.open(out / "icon_adaptive_foreground.png")
    favicon = Image.open(out / "favicon.png")
    assert apple.size == (1024, 1024) and apple.mode == "RGB"
    assert play.size == (512, 512)
    assert adaptive.size == (1024, 1024) and adaptive.mode == "RGBA"
    assert favicon.size == (64, 64)


def test_ui_strings_stay_platform_neutral():
    blob = " ".join(
        list(STRINGS["en"].values())
        + list(STRINGS["el"].values())
        + list(EN_COMMENTS)
        + list(EL_COMMENTS)
    ).casefold()
    for needle in ("android", "google", "ios", "iphone", "apple"):
        assert needle not in blob
