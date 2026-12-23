"""Regenerate every Budget Animal platform icon from one 1024×1024 master PNG.

Usage:
    python scripts/build_icons.py
    python scripts/build_icons.py path/to/master.png --out assets
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BG = (11, 15, 20)
MINT = (124, 255, 178)
TEXT = (247, 244, 255)
SAFE_ZONE = 0.66


def _load_master(path: Path) -> Image.Image:
    image = Image.open(path).convert("RGBA")
    if image.size != (1024, 1024):
        image = image.resize((1024, 1024), Image.Resampling.LANCZOS)
    return image


def _opaque_rgb(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    canvas = Image.new("RGB", size, BG)
    fitted = image.convert("RGBA").resize(size, Image.Resampling.LANCZOS)
    canvas.paste(fitted, mask=fitted.split()[-1])
    return canvas


def _knockout_background(master: Image.Image) -> Image.Image:
    """Turn the dark tile into transparency so adaptive masks keep the emblem."""

    rgba = master.convert("RGBA")
    pixels = rgba.load()
    width, height = rgba.size
    for y in range(height):
        for x in range(width):
            r, g, b, a = pixels[x, y]
            if abs(r - BG[0]) < 18 and abs(g - BG[1]) < 18 and abs(b - BG[2]) < 18:
                pixels[x, y] = (r, g, b, 0)
            else:
                pixels[x, y] = (r, g, b, a)
    return rgba


def _adaptive_foreground(master: Image.Image) -> Image.Image:
    canvas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    inner = int(1024 * SAFE_ZONE)
    artwork = _knockout_background(master).resize((inner, inner), Image.Resampling.LANCZOS)
    offset = (1024 - inner) // 2
    canvas.paste(artwork, (offset, offset), artwork)
    return canvas


def _feature_graphic() -> Image.Image:
    image = Image.new("RGB", (1024, 500), BG)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1024, 12), fill=MINT)
    draw.ellipse((72, 150, 272, 350), outline=MINT, width=10)
    draw.polygon([(172, 188), (214, 292), (130, 292)], fill=MINT)
    font_title = _font(64)
    font_tag = _font(28)
    draw.text((320, 180), "Budget Animal", font=font_title, fill=TEXT)
    draw.text((320, 270), "Log spending. Keep the month in view.", font=font_tag, fill=MINT)
    return image


def _font(size: int) -> ImageFont.ImageFont:
    for candidate in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ):
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def build_icons(master_path: Path, out_dir: Path) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    master = _load_master(master_path)
    outputs = {
        "icon.png": _opaque_rgb(master, (1024, 1024)),
        "icon_play_512.png": _opaque_rgb(master, (512, 512)),
        "icon_adaptive_foreground.png": _adaptive_foreground(master),
        "icon_android.png": _adaptive_foreground(master),
        "favicon.png": _opaque_rgb(master, (64, 64)),
        "splash.png": _opaque_rgb(master, (1280, 1280)),
        "play_feature_graphic.png": _feature_graphic(),
    }
    written: dict[str, Path] = {}
    for name, image in outputs.items():
        path = out_dir / name
        image.save(path, format="PNG")
        written[name] = path
    return written


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master", nargs="?", default=str(root / "assets" / "icon.png"))
    parser.add_argument("--out", default=str(root / "assets"))
    args = parser.parse_args()
    written = build_icons(Path(args.master), Path(args.out))
    for name, path in written.items():
        print(f"{name}: {path}")


if __name__ == "__main__":
    main()
