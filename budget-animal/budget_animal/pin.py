"""Optional 4–6 digit PIN lock.

The hash lives in a sidecar next to the store so the lock screen can run
before any financial JSON is opened. The PIN itself is never written down.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from budget_animal.errors import ExpenseError
from budget_animal.storage import atomic_write_bytes, restrict_file

ITERATIONS = 600_000
MIN_ITERATIONS = 100_000
MAX_ITERATIONS = 2_000_000
MAX_FAILURES_BEFORE_LOCK = 5
BASE_LOCK_SECONDS = 30
MAX_LOCK_SECONDS = 3600
_PIN_RE_LEN = range(4, 7)


class PinError(ExpenseError):
    """The PIN could not be set or checked."""


@dataclass(frozen=True, slots=True)
class PinRecord:
    salt_hex: str
    hash_hex: str
    iterations: int
    failed_attempts: int = 0
    lock_until: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "salt_hex": self.salt_hex,
            "hash_hex": self.hash_hex,
            "iterations": self.iterations,
            "failed_attempts": self.failed_attempts,
            "lock_until": self.lock_until,
        }


def pin_sidecar_path(store_path: Path) -> Path:
    return Path(store_path).with_name(Path(store_path).name + ".pin.json")


def validate_pin(pin: str) -> str:
    if (
        not isinstance(pin, str)
        or not pin.isascii()
        or not pin.isdigit()
        or len(pin) not in _PIN_RE_LEN
    ):
        raise PinError("Use a 4 to 6 digit PIN.")
    return pin


def hash_pin(pin: str, *, salt: bytes | None = None, iterations: int = ITERATIONS) -> PinRecord:
    cleaned = validate_pin(pin)
    salt_bytes = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", cleaned.encode("utf-8"), salt_bytes, iterations)
    return PinRecord(
        salt_hex=salt_bytes.hex(),
        hash_hex=digest.hex(),
        iterations=iterations,
    )


def verify_pin(pin: str, record: PinRecord) -> bool:
    try:
        cleaned = validate_pin(pin)
    except PinError:
        return False
    salt = bytes.fromhex(record.salt_hex)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        cleaned.encode("utf-8"),
        salt,
        record.iterations,
    )
    return hmac.compare_digest(digest.hex(), record.hash_hex)


def lock_seconds_for(failed_attempts: int) -> int:
    """After 5 failures: 30s, then 60s, 120s, and so on."""

    if failed_attempts < MAX_FAILURES_BEFORE_LOCK:
        return 0
    extra = min(failed_attempts - MAX_FAILURES_BEFORE_LOCK, 16)
    return min(BASE_LOCK_SECONDS * (2**extra), MAX_LOCK_SECONDS)


class PinStore:
    def __init__(self, store_path: Path) -> None:
        self.path = pin_sidecar_path(store_path)

    def enabled(self) -> bool:
        return self.path.exists()

    def damaged(self) -> bool:
        return self.path.exists() and self.load() is None

    def load(self) -> PinRecord | None:
        if not self.path.exists():
            return None
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        if not isinstance(payload, dict):
            return None
        try:
            salt_hex = str(payload["salt_hex"])
            hash_hex = str(payload["hash_hex"])
            if not salt_hex or not hash_hex:
                return None
            bytes.fromhex(salt_hex)
            bytes.fromhex(hash_hex)
            iterations = int(payload.get("iterations", ITERATIONS))
            failed_attempts = int(payload.get("failed_attempts", 0))
            if iterations < MIN_ITERATIONS or iterations > MAX_ITERATIONS or failed_attempts < 0:
                return None
            lock_until = payload.get("lock_until")
            if lock_until is not None and not isinstance(lock_until, str):
                return None
            return PinRecord(
                salt_hex=salt_hex,
                hash_hex=hash_hex,
                iterations=iterations,
                failed_attempts=failed_attempts,
                lock_until=lock_until,
            )
        except (KeyError, TypeError, ValueError):
            return None

    def save(self, record: PinRecord) -> None:
        text = json.dumps(record.to_dict(), indent=2) + "\n"
        atomic_write_bytes(self.path, text.encode("utf-8"))
        restrict_file(self.path)

    def set_pin(self, pin: str, *, current: str | None = None) -> None:
        if self.path.exists():
            existing = self.load()
            if existing is None:
                raise PinError("The PIN file is damaged. Erase all data to set a new PIN.")
            if current is None or not self.unlock(current):
                raise PinError("Current PIN is wrong.")
        self.save(hash_pin(pin))

    def disable(self, current: str) -> None:
        if not self.unlock(current):
            raise PinError("Current PIN is wrong.")
        self.clear()

    def clear(self) -> None:
        try:
            self.path.unlink(missing_ok=True)
        except OSError:
            pass

    def locked_remaining(self, *, now: datetime | None = None) -> int:
        if self.damaged():
            return MAX_LOCK_SECONDS
        record = self.load()
        if record is None or not record.lock_until:
            return 0
        moment = now or datetime.now(timezone.utc)
        try:
            until = datetime.fromisoformat(record.lock_until)
        except ValueError:
            return 0
        if until.tzinfo is None:
            until = until.replace(tzinfo=timezone.utc)
        remaining = int((until - moment).total_seconds())
        return max(remaining, 0)

    def unlock(self, pin: str, *, now: datetime | None = None) -> bool:
        if not self.path.exists():
            return True
        record = self.load()
        if record is None:
            return False
        moment = now or datetime.now(timezone.utc)
        if self.locked_remaining(now=moment) > 0:
            return False
        if verify_pin(pin, record):
            self.save(
                PinRecord(
                    salt_hex=record.salt_hex,
                    hash_hex=record.hash_hex,
                    iterations=record.iterations,
                    failed_attempts=0,
                    lock_until=None,
                )
            )
            return True
        failed = record.failed_attempts + 1
        wait = lock_seconds_for(failed)
        until = None
        if wait:
            until = (moment + timedelta(seconds=wait)).isoformat()
        self.save(
            PinRecord(
                salt_hex=record.salt_hex,
                hash_hex=record.hash_hex,
                iterations=record.iterations,
                failed_attempts=failed,
                lock_until=until,
            )
        )
        return False
