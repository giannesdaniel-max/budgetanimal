"""Checks that do not need a browser."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from toolkit.content import load_content
from toolkit.paths import SAMPLE, SAMPLE_EL
from toolkit.safety import assert_recap_safe, find_money


def _assert_ten_posts(path: Path, language: str) -> None:
    data = load_content(path)
    assert len(data["posts"]) == 10
    assert data["posts"][0]["language"] == language
    templates = {slide["template"] for post in data["posts"] for slide in post["slides"]}
    assert templates == {"hook", "tip", "night_recap", "cta"}
    for post in data["posts"]:
        for slide in post["slides"]:
            if slide["template"] == "night_recap":
                assert_recap_safe(slide, where=post["id"])


def test_english_sample_is_the_default():
    _assert_ten_posts(SAMPLE, "en")
    data = load_content(SAMPLE)
    blob = " ".join(
        str(slide.get("headline") or slide.get("title") or "")
        for post in data["posts"]
        for slide in post["slides"]
    )
    assert "Sunday morning" in blob
    assert "Θεσσαλονίκη" not in blob


def test_greek_sample_stays_available():
    _assert_ten_posts(SAMPLE_EL, "el")


def test_money_detector_catches_amounts():
    assert find_money("€8.00")
    assert find_money("8,00 €")
    assert find_money("EUR 12")
    assert find_money("12.50")
    assert find_money("Drinks 48%") is None
