"""Folders used by the content toolkit."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS = ASSETS / "fonts"
LOGO = ASSETS / "logo.png"
TEMPLATES = ROOT / "templates"
MOCKUPS = ROOT / "mockups"
POSTS = ROOT / "posts"
OUTPUT = ROOT / "output"
EXAMPLES = ROOT / "examples"
SAMPLE = POSTS / "sample.yaml"
SAMPLE_EL = POSTS / "sample-el.yaml"
