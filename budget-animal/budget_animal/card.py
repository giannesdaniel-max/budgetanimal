"""A 9:16 story card. Money never appears on it."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from budget_animal.display import story_date_label
from budget_animal.recap import NightRecap, card_lines
from budget_animal.theme import DARK, LIGHT, display_category_color, palette_for, resolve_mode

_MONEY = re.compile(
    r"(€|\bEUR\b|\beuros?\b|\bευρώ\b|\d+[.,]\d{2})",
    re.IGNORECASE,
)

WIDTH = 1080
HEIGHT = 1920
_FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"


@dataclass(frozen=True, slots=True)
class CounterLine:
    emoji: str
    name: str
    count: int


def render_story_card(
    recap: NightRecap,
    path: Path,
    *,
    language: str = "en",
    counters: tuple[CounterLine, ...] = (),
    mode: str = LIGHT,
) -> Path:
    """Draw the card. Callers must not pass euro amounts. Counters are opt-in."""

    mode = resolve_mode(mode)
    palette = palette_for(mode)
    bg = _hex(palette.bg)
    text = _hex(palette.text)
    muted = _hex(palette.muted)
    primary = _hex(palette.primary)
    on_primary = _hex(palette.on_primary)

    drawn = list(card_lines(recap, language=language))
    title = recap.title_el if language == "el" else recap.title_en
    date_label = story_date_label(recap.night, language)
    drawn.extend([title, recap.comment, date_label, "BUDGET ANIMAL"])
    for item in recap.slices:
        drawn.append(item.name)
        drawn.append(f"{item.percent}%")
    for counter in counters:
        drawn.append(f"{counter.name}  ×{counter.count}")
    counted = "ΜΕΤΡΗΘΗΚΑΝ" if language == "el" else "COUNTED"
    drawn.append(counted)
    assert_share_safe(drawn)

    image = Image.new("RGB", (WIDTH, HEIGHT), bg)
    draw = ImageDraw.Draw(image)
    font_big = _font(92, bold=True)
    font_mid = _font(54, bold=True)
    font_body = _font(40)
    font_small = _font(32, bold=True)

    draw.rectangle((0, 0, WIDTH, 18), fill=primary)
    logo_path = Path(__file__).resolve().parent.parent / "assets" / "logo.png"
    if logo_path.is_file():
        emblem = Image.open(logo_path).convert("RGBA").resize((72, 72), Image.Resampling.LANCZOS)
        image.paste(emblem, (80, 40), emblem)
    y = 120
    draw.text((168, y), "BUDGET ANIMAL", font=font_small, fill=primary if mode == DARK else on_primary)
    y += 90
    draw.text((80, y), date_label, font=font_small, fill=muted)
    y += 80
    y = _wrap(draw, title, font_big, text, 80, y, 920)
    y += 30
    y = _wrap(draw, recap.comment, font_body, muted, 80, y, 920)
    y += 50
    for item in recap.slices:
        # Names only. Amounts never appear. Category color is a bar, not a money cue.
        bar = _hex(display_category_color(item.color, mode))
        draw.text((80, y), item.name, font=font_mid, fill=text)
        draw.text((860, y), f"{item.percent}%", font=font_mid, fill=text)
        y += 78
        bar_width = int(920 * item.percent / 100)
        draw.rounded_rectangle((80, y, 80 + max(bar_width, 8), y + 14), radius=7, fill=bar)
        y += 48
    if counters:
        y += 20
        draw.text((80, y), counted, font=font_small, fill=muted)
        y += 60
        for counter in counters:
            draw.text((80, y), f"{counter.name}  ×{counter.count}", font=font_body, fill=text)
            y += 64
    draw.text((80, HEIGHT - 140), "budget animal", font=font_small, fill=muted)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="PNG")
    return path


def assert_share_safe(lines: list[str]) -> None:
    """Refuse to draw a card that contains currency or a money-looking amount."""

    for line in lines:
        if _MONEY.search(line or ""):
            raise ValueError("The share card cannot include money.")


def _font(size: int, *, bold: bool = False) -> ImageFont.ImageFont:
    names = (
        ("Nunito-Bold.ttf", "Nunito-Regular.ttf")
        if bold
        else ("Nunito-Regular.ttf", "Nunito-SemiBold.ttf")
    )
    candidates = [_FONT_DIR / name for name in names]
    candidates.extend(
        Path(candidate)
        for candidate in (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        )
    )
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size=size)
    return ImageFont.load_default()


def _wrap(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.ImageFont,
    fill: tuple[int, int, int],
    x: int,
    y: int,
    width: int,
) -> int:
    words = text.split()
    line = ""
    for word in words:
        trial = word if not line else f"{line} {word}"
        if draw.textlength(trial, font=font) <= width:
            line = trial
            continue
        draw.text((x, y), line, font=font, fill=fill)
        y += int(font.size * 1.25) if hasattr(font, "size") else 48
        line = word
    if line:
        draw.text((x, y), line, font=font, fill=fill)
        y += int(getattr(font, "size", 40) * 1.35)
    return y


def _hex(value: str) -> tuple[int, int, int]:
    raw = value.removeprefix("#")
    return int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16)
