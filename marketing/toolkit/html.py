"""Turn one slide dict into a full HTML page."""

from __future__ import annotations

import html

from toolkit.paths import FONTS, LOGO, TEMPLATES

LIGHT = {
    "bg": "#FBE6D2",
    "surface": "#FFF9F2",
    "raised": "#F3D6BC",
    "line": "#E2C3A6",
    "text": "#2A2233",
    "muted": "#6F6478",
    "primary": "#9EDC8A",
    "on_primary": "#1B2A12",
    "accent": "#FF7A59",
    "positive": "#1F8A5B",
}

DARK = {
    "bg": "#17121F",
    "surface": "#221A2E",
    "raised": "#2D2339",
    "line": "#3B2F4A",
    "text": "#F8F1FF",
    "muted": "#B7A9C9",
    "primary": "#C9E887",
    "on_primary": "#1A2208",
    "accent": "#F5A4BD",
    "positive": "#91D7B4",
}

LIGHT_BARS = ("#1E7F78", "#B8326E", "#9A6A00", "#3F55B8", "#7A45B8", "#C45C26")
DARK_BARS = ("#A0DAD1", "#F5B2C9", "#F5DBA4", "#C4CBF5", "#D9C4F5", "#F0B48A")

SIZES = {
    "carousel": (1080, 1350),
    "story": (1080, 1920),
}

FALLBACKS = {
    "en": {
        "hook_kicker": "Night out",
        "tip_kicker": "Note",
        "counted": "COUNTED",
        "cta_button": "see the profile",
        "cta_note": "Stays on the phone. No account.",
    },
    "el": {
        "hook_kicker": "Έξοδος",
        "tip_kicker": "Σημείωση",
        "counted": "ΜΕΤΡΗΘΗΚΑΝ",
        "cta_button": "δες το προφίλ",
        "cta_note": "Μένει στο κινητό. Χωρίς λογαριασμό.",
    },
}


def palette_for(theme: str) -> dict[str, str]:
    return DARK if theme == "dark" else LIGHT


def bars_for(theme: str) -> tuple[str, ...]:
    return DARK_BARS if theme == "dark" else LIGHT_BARS


def render_slide_html(
    slide: dict,
    *,
    fmt: str,
    slide_no: int,
    slide_count: int,
) -> str:
    theme = slide["theme"]
    language = slide.get("language") or "en"
    palette = palette_for(theme)
    width, height = SIZES[fmt]
    css = (TEMPLATES / "slide.css").read_text(encoding="utf-8")
    body = _slide_body(slide, theme, language)
    vars_css = "\n".join(f"  --{key}: {value};" for key, value in palette.items())
    font_css = _font_faces()
    return f"""<!DOCTYPE html>
<html lang="{language}">
<head>
  <meta charset="utf-8">
  <title>Budget Animal slide</title>
  <style>
{font_css}
:root {{
{vars_css}
  --width: {width}px;
  --height: {height}px;
}}
{css}
  </style>
</head>
<body class="theme-{theme} format-{fmt} template-{slide["template"]} lang-{language}">
  <main class="slide">
    <div class="bar"></div>
    <header class="brand">
      <img src="{_logo_src()}" alt="">
      <span>BUDGET ANIMAL</span>
    </header>
    {body}
    <footer class="foot">
      <span>budget animal</span>
      <span>{slide_no} / {slide_count}</span>
    </footer>
  </main>
</body>
</html>
"""


def _font_faces() -> str:
    faces = (
        ("Nunito-Regular.ttf", 400),
        ("Nunito-SemiBold.ttf", 600),
        ("Nunito-Bold.ttf", 700),
        ("Nunito-ExtraBold.ttf", 800),
    )
    chunks = []
    for name, weight in faces:
        path = FONTS / name
        chunks.append(
            "@font-face {"
            f"font-family: Nunito; src: url('{path.as_uri()}') format('truetype');"
            f"font-weight: {weight}; font-style: normal; font-display: block;"
            "}"
        )
    return "\n".join(chunks)


def _logo_src() -> str:
    import base64

    data = base64.b64encode(LOGO.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{data}"


def _e(value: object) -> str:
    return html.escape(str(value or ""), quote=True)


def _copy(language: str) -> dict[str, str]:
    return FALLBACKS["el"] if language == "el" else FALLBACKS["en"]


def _slide_body(slide: dict, theme: str, language: str) -> str:
    template = slide["template"]
    if template == "hook":
        return _hook(slide, language)
    if template == "tip":
        return _tip(slide, language)
    if template == "night_recap":
        return _recap(slide, theme, language)
    return _cta(slide, language)


def _hook(slide: dict, language: str) -> str:
    kicker = _e(slide.get("kicker") or _copy(language)["hook_kicker"])
    headline = _e(slide.get("headline") or "")
    sub = _e(slide.get("sub") or slide.get("body") or "")
    return f"""
    <section class="content hook">
      <p class="kicker">{kicker}</p>
      <h1>{headline}</h1>
      <p class="sub">{sub}</p>
    </section>
    """


def _tip(slide: dict, language: str) -> str:
    number = _e(slide.get("number") or "")
    kicker = _e(slide.get("kicker") or _copy(language)["tip_kicker"])
    headline = _e(slide.get("headline") or "")
    body = _e(slide.get("body") or "")
    badge = f'<div class="num">{number}</div>' if number else ""
    return f"""
    <section class="content tip">
      {badge}
      <p class="kicker">{kicker}</p>
      <h1>{headline}</h1>
      <p class="sub">{body}</p>
    </section>
    """


def _recap(slide: dict, theme: str, language: str) -> str:
    date = _e(slide.get("date") or "")
    title = _e(slide.get("title") or slide.get("headline") or "")
    comment = _e(slide.get("comment") or slide.get("body") or "")
    bars = bars_for(theme)
    rows = []
    for index, item in enumerate(slide.get("slices") or []):
        if not isinstance(item, dict):
            continue
        name = _e(item.get("name") or "")
        percent = int(item.get("percent") or 0)
        color = item.get("color") or bars[index % len(bars)]
        width = max(percent, 4)
        rows.append(
            f"""
            <div class="slice">
              <div class="slice-top"><span>{name}</span><span>{percent}%</span></div>
              <div class="track"><div class="fill" style="width:{width}%;background:{_e(color)}"></div></div>
            </div>
            """
        )
    counters_html = ""
    counters = slide.get("counters") or []
    if counters:
        label = _e(slide.get("counted_label") or _copy(language)["counted"])
        items = []
        for item in counters:
            if isinstance(item, dict):
                items.append(
                    f"<li>{_e(item.get('name'))}  ×{_e(item.get('count'))}</li>"
                )
        counters_html = f'<p class="counted">{label}</p><ul class="counts">{"".join(items)}</ul>'
    return f"""
    <section class="content recap">
      <p class="kicker">{date}</p>
      <h1>{title}</h1>
      <p class="sub">{comment}</p>
      <div class="slices">{"".join(rows)}</div>
      {counters_html}
    </section>
    """


def _cta(slide: dict, language: str) -> str:
    copy = _copy(language)
    kicker = _e(slide.get("kicker") or "Budget Animal")
    headline = _e(slide.get("headline") or "")
    body = _e(slide.get("body") or slide.get("sub") or "")
    button = _e(slide.get("button") or copy["cta_button"])
    note = _e(slide.get("note") or copy["cta_note"])
    return f"""
    <section class="content cta">
      <p class="kicker">{kicker}</p>
      <h1>{headline}</h1>
      <p class="sub">{body}</p>
      <div class="cta-btn">{button}</div>
      <p class="note">{note}</p>
    </section>
    """
