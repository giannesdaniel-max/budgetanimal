"""Regenerate Budget Animal icons from the transparent logo and solid tile.

The transparent PNG is used for in-app artwork, the spinner, and adaptive
foregrounds. The solid dark JPEG/PNG is used for store icons, favicons,
splash screens, and other tiles that need an opaque background.

Usage:
    python scripts/build_icons.py
    python scripts/build_icons.py --logo path/to/logo.png --solid path/to/tile.jpg --out assets
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BG = (13, 13, 13)
BG_HEX = "#0D0D0D"
BURGUNDY = (122, 28, 52)
GRAY = (168, 164, 160)
TEXT = (247, 244, 255)
SAFE_ZONE = 0.66
MASKABLE_ZONE = 0.80
EMBLEM_PAD = 0.04


def _open_rgba(path: Path) -> Image.Image:
    return Image.open(path).convert("RGBA")


def _open_rgb(path: Path) -> Image.Image:
    image = Image.open(path)
    if image.mode == "RGB":
        return image
    canvas = Image.new("RGB", image.size, BG)
    rgba = image.convert("RGBA")
    canvas.paste(rgba, mask=rgba.split()[-1])
    return canvas


def _resize(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    return image.resize(size, Image.Resampling.LANCZOS)


def _opaque_rgb(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    fitted = _resize(image.convert("RGB"), size)
    if fitted.mode != "RGB":
        canvas = Image.new("RGB", size, BG)
        canvas.paste(fitted)
        return canvas
    return fitted


def _alpha_bbox(image: Image.Image, threshold: int = 8) -> tuple[int, int, int, int]:
    alpha = image.convert("RGBA").getchannel("A")
    mask = alpha.point(lambda value: 255 if value > threshold else 0)
    box = mask.getbbox()
    if box is None:
        return (0, 0, image.width, image.height)
    return box


def crop_emblem(image: Image.Image, pad_ratio: float = EMBLEM_PAD) -> Image.Image:
    """Crop to the visible emblem and keep a little transparent padding."""

    rgba = image.convert("RGBA")
    left, top, right, bottom = _alpha_bbox(rgba)
    width = right - left
    height = bottom - top
    pad = int(max(width, height) * pad_ratio)
    left = max(0, left - pad)
    top = max(0, top - pad)
    right = min(rgba.width, right + pad)
    bottom = min(rgba.height, bottom + pad)
    cropped = rgba.crop((left, top, right, bottom))
    side = max(cropped.width, cropped.height)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    offset = ((side - cropped.width) // 2, (side - cropped.height) // 2)
    canvas.paste(cropped, offset, cropped)
    return canvas


def _paste_centered(canvas: Image.Image, artwork: Image.Image, box: int) -> Image.Image:
    fitted = _resize(artwork, (box, box))
    offset = ((canvas.width - box) // 2, (canvas.height - box) // 2)
    if fitted.mode == "RGBA":
        canvas.paste(fitted, offset, fitted)
    else:
        canvas.paste(fitted, offset)
    return canvas


def _adaptive_foreground(logo: Image.Image) -> Image.Image:
    canvas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    inner = int(1024 * SAFE_ZONE)
    return _paste_centered(canvas, crop_emblem(logo), inner)


def _maskable_icon(solid: Image.Image, size: int) -> Image.Image:
    canvas = Image.new("RGB", (size, size), BG)
    inner = int(size * MASKABLE_ZONE)
    tile = _opaque_rgb(solid, (inner, inner))
    offset = (size - inner) // 2
    canvas.paste(tile, (offset, offset))
    return canvas


def _feature_graphic(logo: Image.Image) -> Image.Image:
    image = Image.new("RGB", (1024, 500), BG)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1024, 12), fill=BURGUNDY)
    emblem = crop_emblem(logo).resize((220, 220), Image.Resampling.LANCZOS)
    image.paste(emblem, (64, 140), emblem)
    font_title = _font(64)
    font_tag = _font(28)
    draw.text((320, 180), "Budget Animal", font=font_title, fill=TEXT)
    draw.text((320, 270), "Log spending. Keep the month in view.", font=font_tag, fill=GRAY)
    return image


def _font(size: int) -> ImageFont.ImageFont:
    for candidate in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ):
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def _save_png(image: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="PNG", optimize=True)


def build_icons(
    solid_path: Path,
    logo_path: Path,
    out_dir: Path,
) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    solid = _open_rgb(solid_path)
    logo = _open_rgba(logo_path)
    emblem = crop_emblem(logo)

    outputs: dict[str, Image.Image] = {
        "icon.png": _opaque_rgb(solid, (1024, 1024)),
        "icon_play_512.png": _opaque_rgb(solid, (512, 512)),
        "icon_adaptive_foreground.png": _adaptive_foreground(logo),
        "icon_android.png": _adaptive_foreground(logo),
        "favicon.png": _opaque_rgb(solid, (64, 64)),
        "splash.png": _opaque_rgb(solid, (1280, 1280)),
        "splash_dark.png": _opaque_rgb(solid, (1280, 1280)),
        "play_feature_graphic.png": _feature_graphic(logo),
        "logo.png": _resize(emblem, (256, 256)),
        "logo_spinner.png": _resize(emblem, (128, 128)),
        "icons/loading-animation.png": _resize(emblem, (256, 256)),
        "icons/icon-192.png": _opaque_rgb(solid, (192, 192)),
        "icons/icon-512.png": _opaque_rgb(solid, (512, 512)),
        "icons/icon-maskable-192.png": _maskable_icon(solid, 192),
        "icons/icon-maskable-512.png": _maskable_icon(solid, 512),
        "icons/apple-touch-icon-192.png": _opaque_rgb(solid, (192, 192)),
        "icons/Icon-192.png": _opaque_rgb(solid, (192, 192)),
        "icons/Icon-512.png": _opaque_rgb(solid, (512, 512)),
        "icons/Icon-maskable-192.png": _maskable_icon(solid, 192),
        "icons/Icon-maskable-512.png": _maskable_icon(solid, 512),
    }
    written: dict[str, Path] = {}
    for name, image in outputs.items():
        path = out_dir / name
        _save_png(image, path)
        written[name] = path
    return written


def _default_solid(root: Path) -> Path:
    for name in ("icon_source.jpg", "icon.png"):
        candidate = root / "assets" / name
        if candidate.is_file():
            return candidate
    return root / "assets" / "icon.png"


def _default_logo(root: Path) -> Path:
    for name in ("logo_source.png", "logo.png", "icon_adaptive_foreground.png"):
        candidate = root / "assets" / name
        if candidate.is_file():
            return candidate
    return root / "assets" / "logo.png"


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master", nargs="?", default=None, help="Optional solid master (legacy positional).")
    parser.add_argument("--solid", default=None, help="Opaque tile source (JPEG or PNG).")
    parser.add_argument("--logo", default=None, help="Transparent emblem PNG.")
    parser.add_argument("--out", default=str(root / "assets"))
    args = parser.parse_args()
    solid = Path(args.solid or args.master or _default_solid(root))
    logo = Path(args.logo or _default_logo(root))
    written = build_icons(solid, logo, Path(args.out))
    for name, path in written.items():
        print(f"{name}: {path}")


if __name__ == "__main__":
    main()
