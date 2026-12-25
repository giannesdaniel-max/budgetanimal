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
    assert flet["android"]["adaptive_icon_background"] == "#0D0D0D"
    assert flet["icon_background"] == "#0D0D0D"
    assert flet["splash"]["color"] == "#0D0D0D"
    assert flet["web"]["title"] == "Budget Animal"
    assert flet["web"]["theme_color"] == "#9EDC8A"
    assert flet["web"]["background_color"] == "#FBE6D2"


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
    solid = tmp_path / "solid.jpg"
    logo = tmp_path / "logo.png"
    Image.new("RGB", (1024, 1024), (13, 13, 13)).save(solid)
    emblem = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    for x in range(300, 724):
        for y in range(300, 724):
            emblem.putpixel((x, y), (122, 28, 52, 255))
    emblem.save(logo)
    out = tmp_path / "out"
    script = ROOT / "scripts" / "build_icons.py"
    result = subprocess.run(
        [
            sys.executable,
            str(script),
            "--solid",
            str(solid),
            "--logo",
            str(logo),
            "--out",
            str(out),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    apple = Image.open(out / "icon.png")
    play = Image.open(out / "icon_play_512.png")
    adaptive = Image.open(out / "icon_adaptive_foreground.png")
    favicon = Image.open(out / "favicon.png")
    spinner = Image.open(out / "logo_spinner.png")
    assert apple.size == (1024, 1024) and apple.mode == "RGB"
    assert play.size == (512, 512)
    assert adaptive.size == (1024, 1024) and adaptive.mode == "RGBA"
    assert favicon.size == (64, 64)
    assert spinner.size == (128, 128) and spinner.mode == "RGBA"
    assert (out / "icons" / "loading-animation.png").is_file()
    assert (out / "icons" / "icon-192.png").is_file()


def test_ui_strings_stay_platform_neutral():
    blob = " ".join(
        list(STRINGS["en"].values())
        + list(STRINGS["el"].values())
        + list(EN_COMMENTS)
        + list(EL_COMMENTS)
    ).casefold()
    for needle in ("android", "google", "ios", "iphone", "apple"):
        assert needle not in blob
