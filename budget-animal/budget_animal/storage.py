"""Atomic, permission-restricted file writes shared by the store, PIN, and keys."""

from __future__ import annotations

import os
import stat
from pathlib import Path

DIR_MODE = 0o700
FILE_MODE = 0o600


def restrict_dir(path: Path) -> None:
    try:
        os.chmod(path, DIR_MODE)
    except OSError:
        # Windows and some network mounts ignore POSIX modes.
        return


def restrict_file(path: Path) -> None:
    try:
        os.chmod(path, FILE_MODE)
    except OSError:
        return


def ensure_private_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    restrict_dir(path)


def atomic_write_bytes(path: Path, data: bytes) -> None:
    """Write ``data`` via a sibling temp file, fsync, then replace.

    The previous file stays in place if the write fails.
    """

    path = Path(path)
    ensure_private_dir(path.parent)
    temporary = path.with_name(path.name + ".tmp")
    try:
        with open(temporary, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        restrict_file(temporary)
        os.replace(temporary, path)
        restrict_file(path)
        _fsync_dir(path.parent)
    except OSError:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def copy_backup(path: Path) -> None:
    """Keep the last known good file as ``<name>.bak`` before overwriting."""

    path = Path(path)
    if not path.exists():
        return
    backup = path.with_name(path.name + ".bak")
    data = path.read_bytes()
    atomic_write_bytes(backup, data)


def file_mode(path: Path) -> int | None:
    try:
        return stat.S_IMODE(path.stat().st_mode)
    except OSError:
        return None


def _fsync_dir(directory: Path) -> None:
    try:
        fd = os.open(directory, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)
