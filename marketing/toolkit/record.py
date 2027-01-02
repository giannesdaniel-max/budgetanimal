"""Record 9:16 mockup pages as MP4 when ffmpeg is available."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from toolkit.paths import MOCKUPS, OUTPUT

MOCKUP_FILES = {
    "log-drink": MOCKUPS / "log-drink.html",
    "reminder": MOCKUPS / "reminder.html",
    "recap-share": MOCKUPS / "recap-share.html",
}

DURATIONS_MS = {
    "log-drink": 9000,
    "reminder": 9000,
    "recap-share": 10000,
}


def record_mockups(
    *,
    names: list[str] | None = None,
    out_dir: Path | None = None,
) -> list[Path]:
    from playwright.sync_api import sync_playwright

    chosen = names or list(MOCKUP_FILES)
    target = Path(out_dir) if out_dir else OUTPUT / "reels"
    target.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            for name in chosen:
                if name not in MOCKUP_FILES:
                    raise ValueError(f"Unknown mockup {name}. Use log-drink, reminder, or recap-share.")
                written.append(_record_one(browser, name, target))
        finally:
            browser.close()
    return written


def _record_one(browser, name: str, target: Path) -> Path:
    html = MOCKUP_FILES[name]
    video_dir = target / f".raw-{name}"
    if video_dir.exists():
        shutil.rmtree(video_dir)
    video_dir.mkdir(parents=True)
    context = browser.new_context(
        viewport={"width": 1080, "height": 1920},
        record_video_dir=str(video_dir),
        record_video_size={"width": 1080, "height": 1920},
        device_scale_factor=1,
    )
    page = context.new_page()
    page.goto(html.as_uri(), wait_until="load")
    page.evaluate("() => document.fonts.ready")
    page.wait_for_timeout(DURATIONS_MS[name])
    video = page.video
    context.close()
    raw = Path(video.path()) if video else None
    webm = target / f"{name}.webm"
    mp4 = target / f"{name}.mp4"
    if raw and raw.exists():
        shutil.move(str(raw), webm)
    shutil.rmtree(video_dir, ignore_errors=True)
    converted = _to_mp4(webm, mp4)
    if converted:
        webm.unlink(missing_ok=True)
        return mp4
    return webm


def _to_mp4(webm: Path, mp4: Path) -> bool:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not webm.exists():
        return False
    result = subprocess.run(
        [
            ffmpeg,
            "-y",
            "-i",
            str(webm),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-an",
            str(mp4),
        ],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0 and mp4.exists()
