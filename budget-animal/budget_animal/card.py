"""A 9:16 story card. Money never appears on it."""

from __future__ import annotations

import re
import unicodedata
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

    draw.rectangle((0, 0, WIDTH, 18), fill=primary)
    logo_path = Path(__file__).resolve().parent.parent / "assets" / "logo.png"
    if logo_path.is_file():
        emblem = Image.open(logo_path).convert("RGBA").resize((72, 72), Image.Resampling.LANCZOS)
        image.paste(emblem, (80, 40), emblem)
    y = 120
    draw.text((168, y), "BUDGET ANIMAL", font=_font_for("BUDGET ANIMAL", 32, bold=True), fill=primary if mode == DARK else on_primary)
    y += 90
    draw.text((80, y), date_label, font=_font_for(date_label, 32, bold=True), fill=muted)
    y += 80
    y = _wrap(draw, title, _font_for(title, 92, bold=True), text, 80, y, 920)
    y += 30
    y = _wrap(draw, recap.comment, _font_for(recap.comment, 40), muted, 80, y, 920)
    y += 50
    for item in recap.slices:
        # Names only. Amounts never appear. Category color is a bar, not a money cue.
        bar = _hex(display_category_color(item.color, mode))
        draw.text((80, y), item.name, font=_font_for(item.name, 54, bold=True), fill=text)
        percent = f"{item.percent}%"
        draw.text((860, y), percent, font=_font_for(percent, 54, bold=True), fill=text)
        y += 78
        bar_width = int(920 * item.percent / 100)
        draw.rounded_rectangle((80, y, 80 + max(bar_width, 8), y + 14), radius=7, fill=bar)
        y += 48
    if counters:
        y += 20
        draw.text((80, y), counted, font=_font_for(counted, 32, bold=True), fill=muted)
        y += 60
        for counter in counters:
            line = f"{counter.name}  ×{counter.count}"
            draw.text((80, y), line, font=_font_for(line, 40), fill=text)
            y += 64
    draw.text((80, HEIGHT - 140), "budget animal", font=_font_for("budget animal", 32, bold=True), fill=muted)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="PNG")
    return path


def assert_share_safe(lines: list[str]) -> None:
    """Refuse to draw a card that contains currency or a money-looking amount."""

    for line in lines:
        if _MONEY.search(line or ""):
            raise ValueError("The share card cannot include money.")


def needs_fallback_font(text: str) -> bool:
    """True when the string has a non-Latin letter, such as Greek."""

    for char in text:
        if not char.isalpha():
            continue
        name = unicodedata.name(char, "")
        if name and "LATIN" not in name:
            return True
    return False


def _font_for(text: str, size: int, *, bold: bool = False) -> ImageFont.ImageFont:
    if needs_fallback_font(text):
        fallback = _truetype(_fallback_names(bold), size)
        if fallback is not None:
            return fallback
    return _font(size, bold=bold)


def _fallback_names(bold: bool) -> tuple[Path, ...]:
    bundled = (
        _FONT_DIR / ("NotoSans-Bold.ttf" if bold else "NotoSans-Regular.ttf"),
        _FONT_DIR / "NotoSans-Regular.ttf",
    )
    system = (
        Path("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    )
    return bundled + system


def _font(size: int, *, bold: bool = False) -> ImageFont.ImageFont:
    names = (
        ("Nunito-Bold.ttf", "Nunito-Regular.ttf")
        if bold
        else ("Nunito-Regular.ttf", "Nunito-SemiBold.ttf")
    )
    loaded = _truetype([_FONT_DIR / name for name in names], size)
    if loaded is not None:
        return loaded
    loaded = _truetype(
        [
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
            Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
        ],
        size,
    )
    return loaded if loaded is not None else ImageFont.load_default()


def _truetype(candidates: list[Path] | tuple[Path, ...], size: int) -> ImageFont.ImageFont | None:
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size=size)
    return None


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
