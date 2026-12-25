"""Reusable spinning Budget Animal logo for loading states."""

from __future__ import annotations

import asyncio
from math import pi
from typing import Any

import flet as ft

SPIN_DURATION_MS = 1800
SPIN_SECONDS = SPIN_DURATION_MS / 1000
SPIN_CURVE = ft.AnimationCurve.LINEAR
LOGO_SRC = "logo.png"
SPINNER_SRC = "logo_spinner.png"
FULL_TURN = 2 * pi


def spin_animation() -> ft.Animation:
    return ft.Animation(duration=SPIN_DURATION_MS, curve=SPIN_CURVE)


def logo_image(size: int = 28, *, src: str = LOGO_SRC) -> ft.Image:
    return ft.Image(
        src=src,
        width=size,
        height=size,
        fit=ft.BoxFit.CONTAIN,
        filter_quality=ft.FilterQuality.HIGH,
    )


@ft.control(isolated=True)
class SpinningLogo(ft.Container):
    """Logo that turns once every 1.8s at a linear speed while it is visible."""

    size: int = 56
    spinning: bool = True
    src: str = SPINNER_SRC

    def init(self) -> None:
        self.width = self.size
        self.height = self.size
        self.alignment = ft.Alignment.CENTER
        self._running = False
        self._task: Any = None
        self._turns = 0.0
        self.rotate = ft.Rotate(angle=0, alignment=ft.Alignment.CENTER)
        self.animate_rotation = spin_animation()
        self.content = logo_image(self.size, src=self.src)

    def did_mount(self) -> None:
        if self.spinning and self.visible is not False:
            self.start()

    def will_unmount(self) -> None:
        self.stop()

    def before_update(self) -> None:
        if self.visible is False or not self.spinning:
            self.stop()
        elif self.spinning and not self._running:
            self.start()

    def start(self) -> None:
        if self._task is not None:
            return
        self.spinning = True
        page = self._page_or_none()
        if page is None:
            self._running = False
            return
        self._running = True
        self._task = page.run_task(self._spin_loop)

    def stop(self) -> None:
        self._running = False
        task = self._task
        self._task = None
        if task is not None:
            cancel = getattr(task, "cancel", None)
            if callable(cancel):
                cancel()

    def _page_or_none(self) -> ft.Page | None:
        try:
            return self.page
        except Exception:
            return None

    async def _spin_loop(self) -> None:
        try:
            while self._running and self.visible is not False and self.spinning:
                self._turns += 1
                self.rotate = ft.Rotate(
                    angle=self._turns * FULL_TURN,
                    alignment=ft.Alignment.CENTER,
                )
                try:
                    self.update()
                except Exception:
                    break
                await asyncio.sleep(SPIN_SECONDS)
        except asyncio.CancelledError:
            return
        finally:
            self._running = False
            self._task = None
