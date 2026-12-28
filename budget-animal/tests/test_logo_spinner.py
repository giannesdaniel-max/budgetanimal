"""New Budget Animal logo assets and the spinning loading indicator."""

from __future__ import annotations

import asyncio
from math import pi
from pathlib import Path

import flet as ft
from PIL import Image

from budget_animal.spinner import (
    FULL_TURN,
    LOGO_SRC,
    SPIN_CURVE,
    SPIN_DURATION_MS,
    SPINNER_SRC,
    SpinningLogo,
    logo_image,
    spin_animation,
)

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
MAX_SPINNER_BYTES = 40_000
MAX_LOGO_BYTES = 80_000
MAX_ICON_BYTES = 800_000


class _FakeTask:
    def __init__(self) -> None:
        self.cancelled = False

    def cancel(self) -> None:
        self.cancelled = True


class _FakePage:
    def __init__(self) -> None:
        self.started = 0
        self.task = _FakeTask()

    def run_task(self, handler):
        self.started += 1
        self.handler = handler
        return self.task


def test_logo_and_icon_assets_are_resized_and_compact():
    logo = Image.open(ASSETS / "logo.png")
    spinner = Image.open(ASSETS / "logo_spinner.png")
    icon = Image.open(ASSETS / "icon.png")
    loading = Image.open(ASSETS / "icons" / "loading-animation.png")
    play = Image.open(ASSETS / "icon_play_512.png")
    adaptive = Image.open(ASSETS / "icon_adaptive_foreground.png")
    splash = Image.open(ASSETS / "splash.png")
    favicon = Image.open(ASSETS / "favicon.png")

    assert logo.size == (256, 256) and logo.mode == "RGBA"
    assert spinner.size == (128, 128) and spinner.mode == "RGBA"
    assert loading.size == (256, 256) and loading.mode == "RGBA"
    assert icon.size == (1024, 1024) and icon.mode == "RGB"
    assert play.size == (512, 512) and play.mode == "RGB"
    assert adaptive.size == (1024, 1024) and adaptive.mode == "RGBA"
    assert splash.size == (1280, 1280) and splash.mode == "RGB"
    assert favicon.size == (64, 64)

    assert (ASSETS / "logo_spinner.png").stat().st_size <= MAX_SPINNER_BYTES
    assert (ASSETS / "logo.png").stat().st_size <= MAX_LOGO_BYTES
    assert (ASSETS / "icon.png").stat().st_size <= MAX_ICON_BYTES
    assert (ASSETS / "logo_spinner.png").stat().st_size < 5_500_000

    # Transparent corners on the in-app emblem, opaque dark tile on the store icon.
    assert logo.getpixel((0, 0))[3] == 0
    assert spinner.getpixel((0, 0))[3] == 0
    assert icon.getpixel((0, 0)) == (13, 13, 13)


def test_pwa_and_maskable_icons_exist():
    for name, size, mode in (
        ("icons/icon-192.png", (192, 192), "RGB"),
        ("icons/icon-512.png", (512, 512), "RGB"),
        ("icons/icon-maskable-192.png", (192, 192), "RGB"),
        ("icons/icon-maskable-512.png", (512, 512), "RGB"),
        ("icons/apple-touch-icon-192.png", (192, 192), "RGB"),
    ):
        image = Image.open(ASSETS / name)
        assert image.size == size
        assert image.mode == mode
        assert image.getpixel((0, 0)) == (13, 13, 13)


def test_windows_ico_keeps_taskbar_sizes():
    ico = Image.open(ASSETS / "budget_animal.ico")
    assert ico.format == "ICO"
    assert set(ico.ico.sizes()) == {
        (16, 16),
        (24, 24),
        (32, 32),
        (48, 48),
        (64, 64),
        (128, 128),
        (256, 256),
    }
    frame = ico.ico.getimage((32, 32)).convert("RGB")
    assert frame.getpixel((0, 0))[0] < 30


def test_web_splash_uses_the_css_spinner_spec():
    html = (ASSETS / "index.html").read_text(encoding="utf-8")
    css = (ASSETS / "ba_spinner.css").read_text(encoding="utf-8")
    for blob in (html, css):
        assert ".ba-spinner" in blob
        assert "animation: ba-spin 1.8s linear infinite;" in blob
        assert "transform-origin: center;" in blob
        assert "@keyframes ba-spin" in blob
        assert "to { transform: rotate(360deg); }" in blob
    assert 'class="ba-spinner"' in html
    assert "icons/loading-animation.png" in html
    manifest = (ASSETS / "manifest.json").read_text(encoding="utf-8")
    assert "icons/icon-192.png" in manifest
    assert "#0D0D0D" in manifest


def test_spin_animation_matches_the_css_timing():
    animation = spin_animation()
    assert SPIN_DURATION_MS == 1800
    assert animation.duration == 1800
    assert animation.curve == ft.AnimationCurve.LINEAR
    assert SPIN_CURVE == ft.AnimationCurve.LINEAR
    assert FULL_TURN == 2 * pi


def test_spinning_logo_widget_uses_resized_asset_and_centered_rotation():
    widget = SpinningLogo(size=48)
    image = logo_image(22)
    assert widget.size == 48
    assert widget.width == 48
    assert widget.height == 48
    assert widget.src == SPINNER_SRC
    assert widget.content is not None
    assert widget.content.src == SPINNER_SRC
    assert widget.animate_rotation.duration == 1800
    assert widget.animate_rotation.curve == ft.AnimationCurve.LINEAR
    assert widget.rotate.alignment == ft.Alignment.CENTER
    assert image.src == LOGO_SRC
    assert image.width == 22


def test_spinning_logo_starts_and_cancels_cleanly():
    widget = SpinningLogo(size=56)
    page = _FakePage()
    widget.start()
    assert widget._running is False
    assert widget._task is None
    assert page.started == 0

    widget._page_or_none = lambda: page  # type: ignore[method-assign]
    widget.start()
    assert widget._running is True
    assert page.started == 1
    assert widget._task is page.task

    widget.stop()
    assert widget._running is False
    assert widget._task is None
    assert page.task.cancelled is True

    widget.stop()
    assert page.task.cancelled is True


def test_spinning_logo_loop_advances_one_turn_then_cancels():
    widget = SpinningLogo(size=40)
    updates = {"count": 0}

    def _update() -> None:
        updates["count"] += 1
        widget._running = False

    widget.update = _update  # type: ignore[method-assign]
    widget._running = True
    widget.spinning = True
    widget.visible = True

    async def scenario() -> None:
        task = asyncio.create_task(widget._spin_loop())
        await asyncio.sleep(0.05)
        task.cancel()
        await task

    asyncio.run(scenario())
    assert widget.rotate.angle == FULL_TURN
    assert updates["count"] == 1
    assert widget._running is False
    assert widget._task is None


def test_pillow_pin_is_unchanged():
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "pillow==13.0.0" in requirements
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "pillow" not in pyproject.casefold() or "pillow==" not in pyproject


def test_app_source_wires_the_spinner_into_loading_states():
    source = (ROOT / "budget_animal" / "app.py").read_text(encoding="utf-8")
    assert "SpinningLogo" in source
    assert "logo_image" in source
    assert "_show_startup_loader" in source
    assert "_show_busy" in source
    assert "page.window.icon" in source
    assert "ProgressRing" not in source
