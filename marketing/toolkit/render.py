"""Render slides to PNG with Playwright."""

from __future__ import annotations

from pathlib import Path

from toolkit.html import SIZES, render_slide_html
from toolkit.paths import OUTPUT, ROOT


def render_posts(
    posts: list[dict],
    *,
    out_dir: Path | None = None,
    only_id: str | None = None,
) -> list[Path]:
    from playwright.sync_api import sync_playwright

    target = Path(out_dir) if out_dir else OUTPUT
    written: list[Path] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            for post in posts:
                if only_id and post["id"] != only_id:
                    continue
                written.extend(_render_post(browser, post, target))
        finally:
            browser.close()
    return written


def _render_post(browser, post: dict, target: Path) -> list[Path]:
    folder = target / post["id"]
    folder.mkdir(parents=True, exist_ok=True)
    tmp = ROOT / ".tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    if post.get("caption"):
        (folder / "caption.txt").write_text(post["caption"] + "\n", encoding="utf-8")
    written: list[Path] = []
    slides = post["slides"]
    count = len(slides)
    for fmt in post["formats"]:
        width, height = SIZES[fmt]
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
        try:
            for index, slide in enumerate(slides, start=1):
                html = render_slide_html(slide, fmt=fmt, slide_no=index, slide_count=count)
                html_path = tmp / f"{post['id']}-{fmt}-{index:02d}.html"
                html_path.write_text(html, encoding="utf-8")
                page.goto(html_path.as_uri(), wait_until="load")
                page.evaluate("() => document.fonts.ready")
                name = f"{fmt}-{index:02d}.png"
                path = folder / name
                page.screenshot(path=str(path), type="png")
                written.append(path)
        finally:
            page.close()
    return written
