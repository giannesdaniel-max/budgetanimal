"""Deep-link and query parsing for log, repeat, and recap launches."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

from budget_animal.i18n import STRINGS
from budget_animal.shortcuts import LOG, RECAP, REPEAT, launch_action

ROOT = Path(__file__).resolve().parents[1]


def test_launch_action_reads_paths_queries_and_deep_links():
    assert launch_action("/log") == LOG
    assert launch_action("/repeat") == REPEAT
    assert launch_action("/?action=log") == LOG
    assert launch_action("action=repeat") == REPEAT
    assert launch_action("budgetanimal://app/log") == LOG
    assert launch_action("budgetanimal://app/repeat") == REPEAT
    assert launch_action("/result", "screen=recap") == RECAP
    assert launch_action("/") is None
    assert launch_action("") is None
    assert launch_action("tab=history") is None


def test_pyproject_enables_mobile_deep_links_without_https():
    payload = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    linking = payload["tool"]["flet"]["deep_linking"]
    assert linking["scheme"] == "budgetanimal"
    assert linking["host"] == "app"
    assert linking["scheme"] not in {"http", "https"}


def test_pwa_manifest_lists_shortcuts_without_money():
    payload = json.loads((ROOT / "assets" / "manifest.json").read_text(encoding="utf-8"))
    shortcuts = payload["shortcuts"]
    urls = {item["url"] for item in shortcuts}
    assert "./?action=log" in urls
    assert "./?action=repeat" in urls
    blob = json.dumps(payload)
    assert "€" not in blob
    assert "$" not in blob


def test_repeat_copy_exists_in_english_and_greek():
    assert STRINGS["en"]["repeat_last_drink"] == "Repeat last drink"
    assert STRINGS["el"]["repeat_last_drink"] == "Επανάληψη τελευταίου ποτού"
    assert STRINGS["en"]["no_previous_drink"]
    assert STRINGS["el"]["no_previous_drink"]
    folded = " ".join(STRINGS["en"].values()).casefold()
    assert "another round" not in folded
    assert "drink more" not in folded


def test_shortcuts_doc_separates_implemented_from_unsupported():
    text = (ROOT / "docs" / "SHORTCUTS.md").read_text(encoding="utf-8")
    folded = text.casefold()
    assert "implemented" in folded
    assert "unsupported" in folded or "not supported" in folded
    assert "widget" in folded
    assert "repeat last drink" in folded
    assert "ελληνικά" in folded or "επανάληψη" in folded
