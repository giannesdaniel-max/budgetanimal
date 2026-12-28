"""Convert the Budget Animal tile into a multi-size Windows .ico.

Each frame is a resize of the solid icon so the Taskbar and window chrome
stay crisp at 16–256 px.

Usage:
    python scripts/build_windows_icon.py
    python scripts/build_windows_icon.py assets/icon.png --out assets/budget_animal.ico
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)


def build_windows_icon(source: Path, destination: Path) -> Path:
    master = Image.open(source).convert("RGBA")
    frames = [
        master.resize((size, size), Image.Resampling.LANCZOS) for size in ICO_SIZES
    ]
    destination.parent.mkdir(parents=True, exist_ok=True)
    frames[-1].save(
        destination,
        format="ICO",
        sizes=[(size, size) for size in ICO_SIZES],
        append_images=frames[:-1],
    )
    return destination


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "source",
        nargs="?",
        default=str(root / "assets" / "icon.png"),
    )
    parser.add_argument(
        "--out",
        default=str(root / "assets" / "budget_animal.ico"),
    )
    args = parser.parse_args()
    written = build_windows_icon(Path(args.source), Path(args.out))
    print(f"wrote {written} ({written.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
