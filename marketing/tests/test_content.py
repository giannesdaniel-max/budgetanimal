"""Checks that do not need a browser."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from toolkit.content import load_content
from toolkit.paths import SAMPLE
from toolkit.safety import assert_recap_safe, find_money


def test_sample_has_ten_posts():
    data = load_content(SAMPLE)
    assert len(data["posts"]) == 10
    templates = {slide["template"] for post in data["posts"] for slide in post["slides"]}
    assert templates == {"hook", "tip", "night_recap", "cta"}


def test_recap_slides_have_no_money():
    data = load_content(SAMPLE)
    for post in data["posts"]:
        for slide in post["slides"]:
            if slide["template"] == "night_recap":
                assert_recap_safe(slide, where=post["id"])


def test_money_detector_catches_euro_amounts():
    assert find_money("8,00 €")
    assert find_money("EUR 12")
    assert find_money("12.50")
    assert find_money("Ποτά 48%") is None
