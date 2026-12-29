"""Launch actions from a deep link, PWA shortcut, or query string.

Flet puts a mobile deep link into ``page.route``. The same parser also
reads the query string the installed web app already uses for recap and
tabs. Unknown text is ignored so a normal launch stays on Home.
"""

from __future__ import annotations

from urllib.parse import parse_qs, urlparse

LOG = "log"
REPEAT = "repeat"
RECAP = "recap"


def launch_action(*parts: object) -> str | None:
    """Return ``log``, ``repeat``, or ``recap`` when the launch asks for one."""

    blob = " ".join(str(part or "") for part in parts).strip()
    if not blob:
        return None
    folded = blob.casefold()
    query = _query_map(blob)
    action = (query.get("action") or query.get("screen") or "").casefold()
    if action in {LOG, REPEAT, RECAP}:
        return action
    path = _path(blob)
    if path in {"/log", "log", "/drink", "drink"}:
        return LOG
    if path in {"/repeat", "repeat"}:
        return REPEAT
    if path in {"/recap", "recap"} or "screen=recap" in folded:
        return RECAP
    if "action=repeat" in folded or "/repeat" in folded:
        return REPEAT
    if "action=log" in folded or "/log" in folded:
        return LOG
    return None


def _query_map(blob: str) -> dict[str, str]:
    found: dict[str, str] = {}
    for chunk in blob.replace("#", " ").split():
        parsed = urlparse(chunk if "://" in chunk or chunk.startswith(("/", "?")) else f"/{chunk}")
        query = parsed.query or (chunk[1:] if chunk.startswith("?") else "")
        if not query and "=" in chunk and "://" not in chunk:
            query = chunk.split("?", 1)[-1]
        for key, values in parse_qs(query, keep_blank_values=False).items():
            if values:
                found[key.casefold()] = values[-1]
    return found


def _path(blob: str) -> str:
    for chunk in blob.split():
        parsed = urlparse(chunk if "://" in chunk or chunk.startswith("/") else f"/{chunk}")
        path = (parsed.path or "").rstrip("/").casefold()
        if path and path != "/":
            return path
        host = (parsed.hostname or "").casefold()
        if host in {LOG, REPEAT, RECAP, "drink"}:
            return host
    return ""
