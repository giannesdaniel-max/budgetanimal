"""Entry point. `flet run` from this folder launches Budget Animal."""

import flet as ft

from budget_animal.app import main
from budget_animal.windows_launch import prepare_windows_taskbar

prepare_windows_taskbar()

if __name__ == "__main__":
    ft.run(main)
