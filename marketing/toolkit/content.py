"""Load a YAML or JSON post file."""

from __future__ import annotations

import json
from pathlib import Path

from toolkit.safety import assert_recap_safe

TEMPLATES = ("hook", "tip", "night_recap", "cta")
THEMES = ("light", "dark")
FORMATS = ("carousel", "story")
LANGUAGES = ("en", "el")


def load_content(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    suffix = path.suffix.lower()
    if suffix in {".yaml", ".yml"}:
        import yaml

        data = yaml.safe_load(raw)
    elif suffix == ".json":
        data = json.loads(raw)
    else:
        raise ValueError(f"Use a .yaml, .yml, or .json file, not {path.name}.")
    if not isinstance(data, dict):
        raise ValueError("The content file must be a mapping with a posts list.")
    posts = data.get("posts")
    if not isinstance(posts, list) or not posts:
        raise ValueError("The content file needs a non-empty posts list.")
    defaults = data.get("defaults") or {}
    if not isinstance(defaults, dict):
        raise ValueError("defaults must be a mapping.")
    cleaned = []
    for index, post in enumerate(posts, start=1):
        cleaned.append(_clean_post(post, defaults, index))
    return {"defaults": defaults, "posts": cleaned}


def _clean_post(post: object, defaults: dict, index: int) -> dict:
    if not isinstance(post, dict):
        raise ValueError(f"Post {index} must be a mapping.")
    post_id = str(post.get("id") or f"post-{index:02d}").strip()
    slides = post.get("slides")
    if not isinstance(slides, list) or not slides:
        raise ValueError(f"{post_id}: add at least one slide.")
    theme = str(post.get("theme") or defaults.get("theme") or "light").strip().lower()
    if theme not in THEMES:
        raise ValueError(f"{post_id}: theme must be light or dark.")
    language = str(post.get("language") or defaults.get("language") or "en").strip().lower()
    if language not in LANGUAGES:
        raise ValueError(f"{post_id}: language must be en or el.")
    formats = post.get("formats") or defaults.get("formats") or list(FORMATS)
    if isinstance(formats, str):
        formats = [formats]
    formats = [str(item).strip().lower() for item in formats]
    for item in formats:
        if item not in FORMATS:
            raise ValueError(f"{post_id}: formats must be carousel and/or story.")
    cleaned_slides = []
    for slide_index, slide in enumerate(slides, start=1):
        cleaned_slides.append(_clean_slide(slide, post_id, slide_index, theme, language))
    return {
        "id": post_id,
        "title": str(post.get("title") or post_id),
        "caption": str(post.get("caption") or "").strip(),
        "theme": theme,
        "language": language,
        "formats": formats,
        "slides": cleaned_slides,
    }


def _clean_slide(slide: object, post_id: str, index: int, theme: str, language: str) -> dict:
    if not isinstance(slide, dict):
        raise ValueError(f"{post_id} slide {index} must be a mapping.")
    template = str(slide.get("template") or "").strip()
    if template not in TEMPLATES:
        raise ValueError(
            f"{post_id} slide {index}: template must be hook, tip, night_recap, or cta."
        )
    cleaned = dict(slide)
    cleaned["template"] = template
    slide_theme = str(slide.get("theme") or theme).strip().lower()
    if slide_theme not in THEMES:
        raise ValueError(f"{post_id} slide {index}: theme must be light or dark.")
    cleaned["theme"] = slide_theme
    cleaned["language"] = language
    if template == "night_recap":
        assert_recap_safe(cleaned, where=f"{post_id} slide {index}")
        slices = cleaned.get("slices") or []
        if not isinstance(slices, list) or not slices:
            raise ValueError(f"{post_id} slide {index}: night_recap needs slices.")
    return cleaned
