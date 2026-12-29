#!/usr/bin/env python3
"""Render Play feature graphics, share cards, and web-build screenshots.

Screenshots need a running `flet run --web` and Playwright. Feature graphics
and share cards only need Pillow and the app package.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[2]
APP = REPO / "budget-animal"
STORE = REPO / "store"
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))

from budget_animal.card import assert_share_safe, render_story_card
from budget_animal.models import default_categories, new_expense
from budget_animal.recap import build_recap

PEACH = (251, 230, 210)
PISTACHIO = (158, 220, 138)
GRAPE = (23, 18, 31)
INK = (42, 34, 51)
CREAM = (255, 249, 242)
CORAL = (255, 122, 89)
MUTED = (111, 100, 120)

EN_SHOTS = (
    ("01-home-light.png", "theme=light&tab=home"),
    ("02-home-dark.png", "theme=dark&tab=home"),
    ("03-recap-light.png", "theme=light&screen=recap"),
    ("05-plans-dark.png", "theme=dark&tab=plans"),
    ("06-history-light.png", "theme=light&tab=history"),
    ("07-categories-light.png", "theme=light&tab=categories"),
    ("08-settings-light.png", "theme=light&tab=settings"),
    ("09-plans-light.png", "theme=light&tab=plans"),
    ("10-history-dark.png", "theme=dark&tab=history"),
    ("11-categories-dark.png", "theme=dark&tab=categories"),
    ("12-settings-dark.png", "theme=dark&tab=settings"),
    ("13-recap-dark.png", "theme=dark&screen=recap"),
)

EL_SHOTS = (
    ("01-home-light.png", "theme=light&tab=home"),
    ("02-home-dark.png", "theme=dark&tab=home"),
    ("03-recap-light.png", "theme=light&screen=recap"),
    ("04-share-card-light.png", None),
)


def _font(size: int, *, bold: bool = False, greek: bool = False) -> ImageFont.ImageFont:
    nunito = APP / "assets" / "fonts" / ("Nunito-Bold.ttf" if bold else "Nunito-Regular.ttf")
    names = []
    if greek:
        names.extend(
            [
                Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
                Path("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"),
            ]
        )
    names.extend(
        [
            nunito,
            APP / "assets" / "fonts" / "Nunito-SemiBold.ttf",
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        ]
    )
    for path in names:
        if path.is_file():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def _rgb_png(image: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").save(path, format="PNG", optimize=True)


def render_feature_graphic(path: Path, *, language: str) -> None:
    image = Image.new("RGB", (1024, 500), PEACH)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1024, 18), fill=PISTACHIO)
    draw.rectangle((0, 482, 1024, 500), fill=CORAL)
    logo = Image.open(APP / "assets" / "logo.png").convert("RGBA")
    logo = logo.resize((168, 168), Image.Resampling.LANCZOS)
    image.paste(logo, (118, 166), logo)
    title = "Budget Animal"
    if language == "el":
        line = "Έξοδος και καθημερινά έξοδα."
        sub = "Χωρίς λογαριασμό. Τα ποσά μένουν στη συσκευή."
    else:
        line = "Nights out and everyday costs."
        sub = "No account. Amounts stay on the device."
    greek = language == "el"
    draw.text((320, 168), title, font=_font(54, bold=True), fill=INK)
    draw.text((320, 246), line, font=_font(26, greek=greek), fill=INK)
    draw.text((320, 292), sub, font=_font(22, greek=greek), fill=MUTED)
    _rgb_png(image, path)


def _demo_recap(language: str):
    night = date(2026, 12, 28)
    expenses = [
        new_expense(
            amount_cents=1500,
            category_id="drinks",
            created_at=__import__("datetime").datetime(2026, 12, 28, 22, 10, tzinfo=__import__("datetime").timezone.utc),
            night_date=night,
            expense_id="n1",
        ),
        new_expense(
            amount_cents=1000,
            category_id="drinks",
            created_at=__import__("datetime").datetime(2026, 12, 28, 23, 10, tzinfo=__import__("datetime").timezone.utc),
            night_date=night,
            expense_id="n2",
        ),
        new_expense(
            amount_cents=1200,
            category_id="entry",
            created_at=__import__("datetime").datetime(2026, 12, 28, 21, 10, tzinfo=__import__("datetime").timezone.utc),
            night_date=night,
            expense_id="n3",
        ),
        new_expense(
            amount_cents=800,
            category_id="taxi",
            created_at=__import__("datetime").datetime(2026, 12, 29, 2, 10, tzinfo=__import__("datetime").timezone.utc),
            night_date=night,
            expense_id="n4",
        ),
    ]
    return build_recap(
        expenses=expenses,
        categories=default_categories(),
        night=night,
        limit_cents=5000,
        language=language,
    )


def render_share_cards() -> None:
    jobs = (
        ("en", "light", STORE / "screenshots" / "en" / "04-share-card-light.png"),
        ("en", "dark", STORE / "screenshots" / "en" / "14-share-card-dark.png"),
        ("el", "light", STORE / "screenshots" / "el" / "04-share-card-light.png"),
        ("el", "dark", STORE / "screenshots" / "el" / "05-share-card-dark.png"),
    )
    for language, mode, path in jobs:
        recap = _demo_recap(language)
        render_story_card(recap, path, language=language, mode=mode)
        image = Image.open(path)
        _rgb_png(image, path)
        blob = " ".join(
            [
                recap.title_el if language == "el" else recap.title_en,
                recap.comment,
                *[f"{item.name} {item.percent}%" for item in recap.slices],
            ]
        )
        assert_share_safe([blob])
        lowered = blob.casefold()
        for needle in ("€", "eur", "euro", "ευρώ"):
            if needle in lowered:
                raise SystemExit(f"share card text still has money: {path}")


def _save_screenshot(raw: Path, dest: Path) -> None:
    image = Image.open(raw)
    if image.size != (1080, 1920):
        image = image.resize((1080, 1920), Image.Resampling.LANCZOS)
    _rgb_png(image, dest)


def capture_screens(base_url: str, *, language: str) -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise SystemExit("Playwright is required to capture web screenshots.") from exc

    shots = EN_SHOTS if language == "en" else tuple(item for item in EL_SHOTS if item[1])
    out_dir = STORE / "screenshots" / language
    tmp = STORE / ".capture-tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=False,
            args=["--enable-unsafe-swiftshader"],
        )
        for name, query in shots:
            context = browser.new_context(viewport={"width": 1080, "height": 1920})
            page = context.new_page()
            page.goto(f"{base_url}/?{query}", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(10000)
            raw = tmp / name
            page.screenshot(path=str(raw), full_page=False)
            _save_screenshot(raw, out_dir / name)
            context.close()
            print(f"captured {language}/{name}")
        browser.close()


def capture_onboarding(base_url: str) -> None:
    from playwright.sync_api import sync_playwright

    tmp = STORE / ".capture-tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=False,
            args=["--enable-unsafe-swiftshader"],
        )
        for theme, name in (("light", "15-onboarding-light.png"), ("dark", "16-onboarding-dark.png")):
            context = browser.new_context(viewport={"width": 1080, "height": 1920})
            page = context.new_page()
            page.goto(
                f"{base_url}/?theme={theme}&onboarding=1",
                wait_until="domcontentloaded",
                timeout=60000,
            )
            page.wait_for_timeout(10000)
            raw = tmp / name
            page.screenshot(path=str(raw), full_page=False)
            _save_screenshot(raw, STORE / "screenshots" / "en" / name)
            context.close()
            print(f"captured en/{name}")
        browser.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="")
    parser.add_argument("--skip-screens", action="store_true")
    parser.add_argument("--onboarding", action="store_true")
    parser.add_argument("--language", choices=("en", "el"), default="en")
    args = parser.parse_args()

    render_feature_graphic(STORE / "graphics" / "feature_graphic_1024x500.png", language="en")
    render_feature_graphic(STORE / "graphics" / "feature_graphic_1024x500_el.png", language="el")
    render_share_cards()
    print("wrote feature graphics and share cards")

    if args.onboarding:
        if not args.base_url:
            raise SystemExit("--base-url is required for onboarding screenshots")
        capture_onboarding(args.base_url.rstrip("/"))
        return
    if not args.skip_screens:
        if not args.base_url:
            raise SystemExit("--base-url is required unless --skip-screens is set")
        capture_screens(args.base_url.rstrip("/"), language=args.language)


if __name__ == "__main__":
    main()
