"""Optional Fernet encryption for the local store.

The key is never hardcoded. Lookup order:

1. ``BUDGET_ANIMAL_KEY`` (url-safe Fernet key) for headless tests and CI
2. The OS keyring, when a backend is actually available
3. A 0600 key file next to the store, created on first use

Headless runs never need an interactive keyring daemon.
"""

from __future__ import annotations

import os
from pathlib import Path

from budget_animal.safe_log import safe_warning
from budget_animal.storage import atomic_write_bytes, restrict_file

try:
    from cryptography.fernet import Fernet, InvalidToken
except Exception:  # iOS builds may omit optional native wheels.
    Fernet = None  # type: ignore[misc, assignment]
    InvalidToken = Exception  # type: ignore[misc, assignment]

MAGIC = b"BAENC1\n"
SERVICE = "budget-animal"
KEY_ENV = "BUDGET_ANIMAL_KEY"


class CryptoError(Exception):
    """The store could not be encrypted or decrypted."""


def key_file_path(store_path: Path) -> Path:
    return Path(store_path).with_name(Path(store_path).name + ".key")


def cryptography_available() -> bool:
    return Fernet is not None


def generate_key() -> bytes:
    if Fernet is None:
        raise CryptoError("Encryption is unavailable on this build.")
    return Fernet.generate_key()


def is_encrypted_blob(data: bytes) -> bool:
    return data.startswith(MAGIC)


def encrypt_bytes(plain: bytes, key: bytes) -> bytes:
    if Fernet is None:
        raise CryptoError("Encryption is unavailable on this build.")
    return MAGIC + Fernet(key).encrypt(plain)


def decrypt_bytes(blob: bytes, key: bytes) -> bytes:
    if not is_encrypted_blob(blob):
        return blob
    if Fernet is None:
        raise CryptoError("Encryption is unavailable on this build.")
    try:
        return Fernet(key).decrypt(blob[len(MAGIC) :])
    except (InvalidToken, ValueError) as exc:
        raise CryptoError("Couldn't decrypt the store.") from exc


def load_or_create_key(store_path: Path, *, create: bool = True) -> bytes | None:
    env = os.environ.get(KEY_ENV, "").strip()
    if env:
        return env.encode("ascii")

    keyring_key = _keyring_get(store_path)
    if keyring_key:
        return keyring_key

    path = key_file_path(store_path)
    if path.exists():
        try:
            stored = path.read_bytes().strip()
        except OSError as exc:
            raise CryptoError("Couldn't read the encryption key.") from exc
        if stored:
            return stored

    if not create:
        return None
    if Fernet is None:
        return None
    key = generate_key()
    if _keyring_set(store_path, key):
        return key
    atomic_write_bytes(path, key + b"\n")
    restrict_file(path)
    return key


def delete_key(store_path: Path) -> None:
    _keyring_delete(store_path)
    path = key_file_path(store_path)
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass


def encryption_status(store_path: Path) -> str:
    env = os.environ.get(KEY_ENV, "").strip()
    if env:
        return "env"
    if _keyring_get(store_path):
        return "keyring"
    if key_file_path(store_path).exists():
        return "file"
    return "off"


def _account(store_path: Path) -> str:
    return str(Path(store_path).resolve())


def _keyring_get(store_path: Path) -> bytes | None:
    try:
        import keyring
        from keyring.errors import KeyringError
    except Exception:
        return None
    try:
        value = keyring.get_password(SERVICE, _account(store_path))
    except Exception:
        return None
    if not value:
        return None
    return value.encode("ascii")


def _keyring_set(store_path: Path, key: bytes) -> bool:
    try:
        import keyring
    except Exception:
        return False
    try:
        keyring.set_password(SERVICE, _account(store_path), key.decode("ascii"))
        stored = keyring.get_password(SERVICE, _account(store_path))
        return stored == key.decode("ascii")
    except Exception:
        safe_warning("Keyring is unavailable; using a local key file.")
        return False


def _keyring_delete(store_path: Path) -> None:
    try:
        import keyring
    except Exception:
        return
    try:
        keyring.delete_password(SERVICE, _account(store_path))
    except Exception:
        return
