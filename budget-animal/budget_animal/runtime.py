"""Pick the store path for this process.

Desktop keeps the existing per-user file. A hosted Flet web session gets its
own directory so two browsers cannot read or overwrite the same JSON.
"""

from __future__ import annotations

import os
from pathlib import Path

from budget_animal.paths import (
    DEVICE_PREF_KEY,
    default_store_path,
    new_device_id,
    normalize_device_id,
    web_store_path,
)


def store_override_set() -> bool:
    return bool(os.environ.get("BUDGET_ANIMAL_STORE", "").strip())


async def resolve_runtime_store_path(page: object, explicit: Path | None = None) -> Path:
    if explicit is not None:
        return Path(explicit)
    if store_override_set() or not bool(getattr(page, "web", False)):
        return default_store_path()
    device_id = await _device_id_for_page(page)
    return web_store_path(device_id)


async def _device_id_for_page(page: object) -> str:
    stored = await _read_device_pref(page)
    cleaned = normalize_device_id(stored)
    if cleaned:
        return cleaned
    created = new_device_id()
    await _write_device_pref(page, created)
    return created


async def _read_device_pref(page: object) -> object:
    prefs = _shared_preferences(page)
    if prefs is None:
        return None
    try:
        return await prefs.get(DEVICE_PREF_KEY)
    except Exception:
        return None


async def _write_device_pref(page: object, device_id: str) -> None:
    prefs = _shared_preferences(page)
    if prefs is None:
        return
    try:
        await prefs.set(DEVICE_PREF_KEY, device_id)
    except Exception:
        return


def _shared_preferences(page: object):
    existing = getattr(page, "_budget_animal_prefs", None)
    if existing is not None:
        return existing
    try:
        import flet as ft

        prefs = ft.SharedPreferences()
        services = getattr(page, "services", None)
        if isinstance(services, list):
            services.append(prefs)
        update = getattr(page, "update", None)
        if callable(update):
            try:
                update()
            except Exception:
                pass
        setattr(page, "_budget_animal_prefs", prefs)
        return prefs
    except Exception:
        return None
