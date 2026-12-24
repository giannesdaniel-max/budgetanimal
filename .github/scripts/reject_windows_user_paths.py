#!/usr/bin/env python3
"""Fail if a tracked file contains a Windows user-profile path with a username.

Generic placeholders such as C:\\Users\\<username> or C:\\Users\\%USERNAME% are
allowed. Built-in profile folders such as Public and Default are allowed.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

# Drive letter, Users folder, then the next path segment.
PROFILE_PATH = re.compile(
    r"(?i)(?<![A-Za-z0-9])[A-Z]:[\\/]+Users[\\/]+([^\\/\s\"'`]+)"
)

PLACEHOLDER_NAMES = {
    "username",
    "user",
    "user-name",
    "user_name",
    "yourname",
    "your-name",
    "your_name",
    "yourusername",
    "your-username",
    "your_username",
    "example",
    "exampleuser",
    "example-user",
    "placeholder",
    "name",
    "public",
    "default",
    "default user",
    "all users",
}


def _normalize(text: str) -> str:
    # Treat escaped separators in source and docs as ordinary path separators.
    return text.replace("\\\\", "\\")


def _is_placeholder(segment: str) -> bool:
    cleaned = segment.strip().rstrip(".,;:)]}")
    if not cleaned:
        return True
    if cleaned[0] in "<{%$*?":
        return True
    if cleaned.startswith("$"):
        return True
    lowered = cleaned.lower()
    if lowered in PLACEHOLDER_NAMES:
        return True
    if lowered.startswith("%") and lowered.endswith("%"):
        return True
    return False


def find_personal_paths(text: str) -> list[str]:
    hits: list[str] = []
    for match in PROFILE_PATH.finditer(_normalize(text)):
        segment = match.group(1)
        if _is_placeholder(segment):
            continue
        hits.append(match.group(0))
    return hits


def tracked_files() -> list[Path]:
    output = subprocess.check_output(["git", "ls-files", "-z"])
    files: list[Path] = []
    for raw in output.split(b"\0"):
        if not raw:
            continue
        files.append(Path(raw.decode("utf-8", "surrogateescape")))
    return files


def main() -> int:
    findings: list[str] = []
    for path in tracked_files():
        if not path.is_file():
            continue
        data = path.read_bytes()
        if b"\0" in data:
            text = data.decode("latin-1")
        else:
            text = data.decode("utf-8", "replace")
        for hit in find_personal_paths(text):
            findings.append(f"{path}: {hit}")

    if findings:
        print("Tracked files contain a Windows user-profile path with a username:")
        for item in findings:
            print(f"  {item}")
        print("Use a generic placeholder instead of a personal profile path.")
        return 1

    print("No personal Windows user-profile paths found in tracked files.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
