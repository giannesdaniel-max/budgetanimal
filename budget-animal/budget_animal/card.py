"""A 9:16 story card. Money never appears on it."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from budget_animal.display import story_date_label
from budget_animal.recap import NightRecap, card_lines
from budget_animal.theme import DARK, LIGHT, display_category_color, palette_for, resolve_mode

# Symbols, ISO codes, and currency words. Decimal amounts stay blocked even
# without a symbol, because 12.50 or 12,50 still looks like money.
_CURRENCY_SYMBOLS = r"€$£¥₹₩₽₺₴₪₫₱₦฿¢₡₲₵₸₼₾﷼"
_CURRENCY_CODES = (
    "EUR|USD|GBP|JPY|CNY|CHF|AUD|CAD|NZD|SEK|NOK|DKK|PLN|CZK|HUF|RON|"
    "BGN|TRY|RUB|INR|KRW|BRL|MXN|ZAR|AED|SAR|HKD|SGD|THB|IDR|MYR|PHP|"
    "ILS|UAH|RSD|HRK|ARS|CLP|COP|PEN|TWD|VND|EGP|NGN|KES|PKR|BDT"
)
_CURRENCY_WORDS = (
    r"euros?|ευρώ|dollars?|pounds?|yen|yuan|rupees?|francs?|pesos?|"
    r"rubles?|roubles?|liras?|reais|dirhams?|riyals?|shekels?|kroner|"
    r"kronor|zlotys?|forints?|korunas?|ringgits?|bahts?"
)
_MONEY = re.compile(
    rf"([{_CURRENCY_SYMBOLS}]|\b(?:{_CURRENCY_CODES})\b|\b(?:{_CURRENCY_WORDS})\b|\d+[.,]\d{{2}})",
    re.IGNORECASE,
)
_GREEK = re.compile(r"[\u0370-\u03FF\u1F00-\u1FFF]")

WIDTH = 1080
HEIGHT = 1920
LAYOUTS = ("classic", "poster", "ribbon")
_FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"


@dataclass(frozen=True, slots=True)
class CounterLine:
    emoji: str
    name: str
    count: int


def resolve_layout(value: object) -> str:
    text = str(value or "").strip().lower()
    return text if text in LAYOUTS else LAYOUTS[0]


def next_layout(value: object) -> str:
    current = resolve_layout(value)
    return LAYOUTS[(LAYOUTS.index(current) + 1) % len(LAYOUTS)]


def story_card_lines(
    recap: NightRecap,
    *,
    language: str = "en",
    counters: tuple[CounterLine, ...] = (),
    layout: str = "classic",
) -> list[str]:
    """Every string the renderer is allowed to paint. No euro amounts."""

    layout = resolve_layout(layout)
    drawn = list(card_lines(recap, language=language))
    title = recap.title_el if language == "el" else recap.title_en
    date_label = story_date_label(recap.night, language)
    drawn.extend([title, recap.comment, date_label, "BUDGET ANIMAL", "budget animal"])
    for item in recap.slices:
        drawn.append(item.name)
        drawn.append(f"{item.percent}%")
        if item.emoji:
            drawn.append(item.emoji)
    for counter in counters:
        drawn.append(f"{counter.name}  ×{counter.count}")
        if counter.emoji:
            drawn.append(counter.emoji)
    counted = "ΚΑΤΑΜΕΤΡΗΣΕΙΣ" if language == "el" else "COUNTS"
    mix = "ΜΕΙΓΜΑ" if language == "el" else "MIX"
    look = layout.upper()
    drawn.extend([counted, mix, look])
    return drawn


def render_story_card(
    recap: NightRecap,
    path: Path,
    *,
    language: str = "en",
    counters: tuple[CounterLine, ...] = (),
    mode: str = LIGHT,
    layout: str = "classic",
) -> Path:
    """Draw the card. Callers must not pass euro amounts. Counters are opt-in."""

    mode = resolve_mode(mode)
    layout = resolve_layout(layout)
    palette = palette_for(mode)
    drawn = story_card_lines(recap, language=language, counters=counters, layout=layout)
    assert_share_safe(drawn)

    image = Image.new("RGB", (WIDTH, HEIGHT), _hex(palette.bg))
    draw = ImageDraw.Draw(image)
    if layout == "poster":
        _draw_poster(image, draw, recap, language, counters, mode, palette)
    elif layout == "ribbon":
        _draw_ribbon(image, draw, recap, language, counters, mode, palette)
    else:
        _draw_classic(image, draw, recap, language, counters, mode, palette)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="PNG")
    return path


def assert_share_safe(lines: list[str]) -> None:
    """Refuse to draw a card that contains currency or a money-looking amount."""

    for line in lines:
        if _MONEY.search(line or ""):
            raise ValueError("The share card cannot include money.")


def _draw_classic(image, draw, recap, language, counters, mode, palette) -> None:
    bg = _hex(palette.bg)
    text = _hex(palette.text)
    muted = _hex(palette.muted)
    primary = _hex(palette.primary)
    on_primary = _hex(palette.on_primary)
    title = recap.title_el if language == "el" else recap.title_en
    date_label = story_date_label(recap.night, language)

    draw.rectangle((0, 0, WIDTH, 18), fill=primary)
    _paste_logo(image, 80, 40)
    y = 120
    draw.text((168, y), "BUDGET ANIMAL", font=_font(32, bold=True, sample="BUDGET ANIMAL"), fill=primary if mode == DARK else on_primary)
    y += 90
    draw.text((80, y), date_label, font=_font(32, bold=True, sample=date_label), fill=muted)
    y += 80
    y = _wrap(draw, title, _font(92, bold=True, sample=title), text, 80, y, 920)
    y += 30
    y = _wrap(draw, recap.comment, _font(40, sample=recap.comment), muted, 80, y, 920)
    y += 50
    y = _draw_bars(draw, recap, mode, text, y, name_size=54, bar_h=14)
    _draw_counters(draw, counters, language, text, muted, y)
    draw.text((80, HEIGHT - 140), "budget animal", font=_font(32, bold=True, sample="budget animal"), fill=muted)
    _ = bg


def _draw_poster(image, draw, recap, language, counters, mode, palette) -> None:
    text = _hex(palette.text)
    muted = _hex(palette.muted)
    primary = _hex(palette.primary)
    on_primary = _hex(palette.on_primary)
    surface = _hex(palette.surface)
    accent = _hex(palette.accent)
    title = recap.title_el if language == "el" else recap.title_en
    date_label = story_date_label(recap.night, language)

    draw.rectangle((0, 0, WIDTH, 18), fill=primary)
    draw.rounded_rectangle((48, 56, WIDTH - 48, HEIGHT - 56), radius=36, fill=surface)
    _paste_logo(image, 88, 88)
    draw.text((176, 104), "BUDGET ANIMAL", font=_font(28, bold=True, sample="BUDGET ANIMAL"), fill=primary if mode == DARK else on_primary)
    draw.text((88, 188), date_label, font=_font(28, bold=True, sample=date_label), fill=muted)
    y = 250
    y = _wrap_centered(draw, title, _font(84, bold=True, sample=title), text, y, 860)
    y += 24
    box_top = y
    comment_font = _font(36, sample=recap.comment)
    comment_bottom = _wrap(draw, recap.comment, comment_font, muted, 120, box_top + 28, 840)
    draw.rounded_rectangle((88, box_top, WIDTH - 88, comment_bottom + 12), radius=24, outline=accent, width=4)
    # Comment was drawn before the outline; redraw on top of the box.
    _wrap(draw, recap.comment, comment_font, text, 120, box_top + 28, 840)
    y = comment_bottom + 56
    y = _draw_bars(draw, recap, mode, text, y, name_size=48, bar_h=22, x=88, width=904)
    _draw_counters(draw, counters, language, text, muted, y, x=88)
    draw.text((88, HEIGHT - 130), "budget animal", font=_font(28, bold=True, sample="budget animal"), fill=muted)


def _draw_ribbon(image, draw, recap, language, counters, mode, palette) -> None:
    text = _hex(palette.text)
    muted = _hex(palette.muted)
    primary = _hex(palette.primary)
    on_primary = _hex(palette.on_primary)
    track = _hex(palette.track)
    title = recap.title_el if language == "el" else recap.title_en
    date_label = story_date_label(recap.night, language)
    mix = "ΜΕΙΓΜΑ" if language == "el" else "MIX"

    draw.rectangle((0, 0, WIDTH, 18), fill=primary)
    _paste_logo(image, 80, 48)
    draw.text((168, 64), "BUDGET ANIMAL", font=_font(30, bold=True, sample="BUDGET ANIMAL"), fill=primary if mode == DARK else on_primary)
    draw.text((80, 150), date_label, font=_font(28, bold=True, sample=date_label), fill=muted)
    y = 210
    y = _wrap(draw, title, _font(80, bold=True, sample=title), text, 80, y, 920)
    y += 36
    draw.text((80, y), mix, font=_font(26, bold=True, sample=mix), fill=muted)
    y += 48
    _draw_stack(image, recap, mode, 80, y, 920, 36, track)
    y += 72
    for item in recap.slices:
        bar = _hex(display_category_color(item.color, mode))
        draw.rounded_rectangle((80, y + 10, 108, y + 38), radius=8, fill=bar)
        draw.text((128, y), item.name, font=_font(40, bold=True, sample=item.name), fill=text)
        percent = f"{item.percent}%"
        draw.text((860, y), percent, font=_font(40, bold=True, sample=percent), fill=text)
        y += 64
    y += 20
    y = _draw_counters(draw, counters, language, text, muted, y)
    comment_top = max(y + 24, HEIGHT - 420)
    draw.rounded_rectangle((64, comment_top, WIDTH - 64, HEIGHT - 180), radius=28, fill=_hex(palette.raised))
    _wrap(draw, recap.comment, _font(36, sample=recap.comment), text, 96, comment_top + 36, 888)
    draw.text((80, HEIGHT - 140), "budget animal", font=_font(32, bold=True, sample="budget animal"), fill=muted)


def _draw_bars(draw, recap, mode, text, y, *, name_size: int, bar_h: int, x: int = 80, width: int = 920) -> int:
    for item in recap.slices:
        bar = _hex(display_category_color(item.color, mode))
        draw.text((x, y), item.name, font=_font(name_size, bold=True, sample=item.name), fill=text)
        percent = f"{item.percent}%"
        draw.text((x + width - 80, y), percent, font=_font(name_size, bold=True, sample=percent), fill=text)
        y += name_size + 24
        bar_width = int(width * item.percent / 100)
        draw.rounded_rectangle((x, y, x + max(bar_width, 8), y + bar_h), radius=bar_h // 2, fill=bar)
        y += bar_h + 34
    return y


def _draw_stack(image: Image.Image, recap, mode, x, y, width, height, track) -> None:
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    overlay_draw.rectangle((0, 0, width, height), fill=(*track, 255))
    if recap.slices:
        cursor = 0
        remaining = width
        for index, item in enumerate(recap.slices):
            bar = _hex(display_category_color(item.color, mode))
            piece = remaining if index == len(recap.slices) - 1 else max(8, int(width * item.percent / 100))
            piece = min(piece, remaining)
            overlay_draw.rectangle((cursor, 0, cursor + piece, height), fill=(*bar, 255))
            cursor += piece
            remaining -= piece
            if remaining <= 0:
                break
    mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, width - 1, height - 1), radius=height // 2, fill=255)
    image.paste(overlay, (x, y), mask)


def _draw_counters(draw, counters, language, text, muted, y, *, x: int = 80) -> int:
    if not counters:
        return y
    counted = "ΚΑΤΑΜΕΤΡΗΣΕΙΣ" if language == "el" else "COUNTS"
    y += 20
    draw.text((x, y), counted, font=_font(32, bold=True, sample=counted), fill=muted)
    y += 60
    for counter in counters:
        line = f"{counter.name}  ×{counter.count}"
        draw.text((x, y), line, font=_font(40, sample=line), fill=text)
        y += 64
    return y


def _paste_logo(image: Image.Image, x: int, y: int) -> None:
    logo_path = Path(__file__).resolve().parent.parent / "assets" / "logo.png"
    if logo_path.is_file():
        emblem = Image.open(logo_path).convert("RGBA").resize((72, 72), Image.Resampling.LANCZOS)
        image.paste(emblem, (x, y), emblem)


def _font(size: int, *, bold: bool = False, sample: str = "") -> ImageFont.ImageFont:
    greek = bool(_GREEK.search(sample or ""))
    if greek:
        names = ("NotoSans-Bold.ttf", "NotoSans-Regular.ttf") if bold else ("NotoSans-Regular.ttf", "NotoSans-Bold.ttf")
    else:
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
            "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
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


def _wrap_centered(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.ImageFont,
    fill: tuple[int, int, int],
    y: int,
    width: int,
) -> int:
    words = text.split()
    line = ""
    lines: list[str] = []
    for word in words:
        trial = word if not line else f"{line} {word}"
        if draw.textlength(trial, font=font) <= width:
            line = trial
            continue
        if line:
            lines.append(line)
        line = word
    if line:
        lines.append(line)
    for item in lines:
        text_w = draw.textlength(item, font=font)
        x = int((WIDTH - text_w) / 2)
        draw.text((x, y), item, font=font, fill=fill)
        y += int(getattr(font, "size", 40) * 1.25)
    return y


def _hex(value: str) -> tuple[int, int, int]:
    raw = value.removeprefix("#")
    return int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16)
