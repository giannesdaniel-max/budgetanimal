#!/usr/bin/env python3
"""Render Instagram slides and record Reel mockups.

Default: python generate.py
  reads posts/sample.yaml (English) and writes PNG files under output/
  Greek sample: python generate.py posts/sample-el.yaml

Other runs:
  python generate.py posts/my-posts.yaml
  python generate.py record
  python generate.py all
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from toolkit.content import load_content
from toolkit.paths import EXAMPLES, OUTPUT, SAMPLE
from toolkit.record import MOCKUP_FILES, record_mockups
from toolkit.render import render_posts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Budget Animal content toolkit")
    parser.add_argument(
        "target",
        nargs="?",
        default=str(SAMPLE),
        help="YAML/JSON file, or: record, all",
    )
    parser.add_argument("--post", help="Render only this post id")
    parser.add_argument("--out", help="Output folder (default: output)")
    parser.add_argument(
        "--examples",
        action="store_true",
        help="Also copy this run into examples/",
    )
    parser.add_argument(
        "--mockup",
        choices=sorted(MOCKUP_FILES),
        help="With record or all, only this mockup",
    )
    args = parser.parse_args(argv)

    out_dir = Path(args.out) if args.out else OUTPUT
    target = args.target

    try:
        if target in {"record", "all"}:
            names = [args.mockup] if args.mockup else None
            videos = record_mockups(names=names, out_dir=out_dir / "reels")
            for path in videos:
                print(path)
            if target == "record":
                _maybe_copy_examples(args.examples, out_dir)
                return 0
            target = str(SAMPLE)

        content_path = Path(target)
        if not content_path.is_file():
            candidate = ROOT / target
            if candidate.is_file():
                content_path = candidate
            else:
                raise FileNotFoundError(f"Cannot find {args.target}")
        data = load_content(content_path)
        written = render_posts(data["posts"], out_dir=out_dir, only_id=args.post)
        print(f"Wrote {len(written)} images to {out_dir}")
        for path in written:
            print(path)
        _maybe_copy_examples(args.examples, out_dir)
        return 0
    except Exception as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        return 1


def _maybe_copy_examples(flag: bool, out_dir: Path) -> None:
    if not flag:
        return
    EXAMPLES.mkdir(parents=True, exist_ok=True)
    for child in out_dir.iterdir():
        dest = EXAMPLES / child.name
        if child.is_dir():
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(child, dest)
        else:
            shutil.copy2(child, dest)
    print(f"Copied examples to {EXAMPLES}")


if __name__ == "__main__":
    sys.exit(main())
