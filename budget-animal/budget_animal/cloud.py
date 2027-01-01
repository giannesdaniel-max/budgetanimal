"""Optional Supabase sync. Off unless BUDGET_ANIMAL_CLOUD is set.

The app talks to Auth and PostgREST with the publishable/anon key and the
signed-in user's JWT. A service-role key is refused. Nothing here runs when
the flag is off, so the local JSON store stays the default.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from budget_animal.paths import cloud_session_path
from budget_animal.repository import BudgetDocument, RepositoryError, document_payload, parse_budget_payload
from budget_animal.storage import atomic_write_bytes, restrict_file

FLAG_ENV = "BUDGET_ANIMAL_CLOUD"
URL_ENV = "SUPABASE_URL"
KEY_ENV = "SUPABASE_ANON_KEY"
PUBLISHABLE_ENV = "SUPABASE_PUBLISHABLE_KEY"
TABLE = "budget_documents"
MIN_PASSWORD = 8
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class CloudError(RepositoryError):
    """Cloud sign-in or sync failed. Local data is left unchanged."""


@dataclass(frozen=True, slots=True)
class CloudConfig:
    url: str
    anon_key: str


@dataclass
class CloudSession:
    email: str
    user_id: str
    access_token: str
    refresh_token: str

    def to_dict(self) -> dict[str, str]:
        return {
            "email": self.email,
            "user_id": self.user_id,
            "refresh_token": self.refresh_token,
        }


def cloud_enabled() -> bool:
    flag = os.environ.get(FLAG_ENV, "").strip().casefold()
    return flag in {"1", "true", "yes", "on"}


def load_cloud_config() -> CloudConfig | None:
    if not cloud_enabled():
        return None
    url = os.environ.get(URL_ENV, "").strip().rstrip("/")
    key = (
        os.environ.get(PUBLISHABLE_ENV, "").strip()
        or os.environ.get(KEY_ENV, "").strip()
    )
    if not url or not key:
        return None
    if _looks_like_service_role(key):
        raise CloudError("Use the publishable or anon key, not a service-role key.")
    if not url.startswith("https://") and not url.startswith("http://127.0.0.1") and not url.startswith("http://localhost"):
        raise CloudError("SUPABASE_URL must be an https URL.")
    return CloudConfig(url=url, anon_key=key)


def validate_email(email: str) -> str:
    cleaned = (email or "").strip()
    if not _EMAIL.fullmatch(cleaned) or len(cleaned) > 254:
        raise CloudError("Enter a valid email address.")
    return cleaned


def validate_password(password: str) -> str:
    if not isinstance(password, str) or len(password) < MIN_PASSWORD:
        raise CloudError("Use a password with at least 8 characters.")
    if len(password) > 128:
        raise CloudError("That password is too long.")
    return password


def load_cloud_session(store_path: Path) -> CloudSession | None:
    path = cloud_session_path(store_path)
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    email = str(payload.get("email", "")).strip()
    user_id = str(payload.get("user_id", "")).strip()
    refresh = str(payload.get("refresh_token", "")).strip()
    if not email or not user_id or not refresh:
        return None
    return CloudSession(email=email, user_id=user_id, access_token="", refresh_token=refresh)


def save_cloud_session(store_path: Path, session: CloudSession) -> None:
    path = cloud_session_path(store_path)
    blob = (json.dumps(session.to_dict(), indent=2) + "\n").encode("utf-8")
    atomic_write_bytes(path, blob)
    restrict_file(path)


def clear_cloud_session(store_path: Path) -> None:
    try:
        cloud_session_path(store_path).unlink(missing_ok=True)
    except OSError:
        pass


class CloudClient:
    def __init__(self, config: CloudConfig, session: CloudSession | None = None) -> None:
        self.config = config
        self.session = session

    def sign_up(self, email: str, password: str) -> CloudSession | None:
        payload = self._auth(
            "/auth/v1/signup",
            {"email": validate_email(email), "password": validate_password(password)},
        )
        return self._session_from_auth(payload, fallback_email=email)

    def sign_in(self, email: str, password: str) -> CloudSession:
        payload = self._auth(
            "/auth/v1/token?grant_type=password",
            {"email": validate_email(email), "password": validate_password(password)},
        )
        session = self._session_from_auth(payload, fallback_email=email)
        if session is None:
            raise CloudError("Sign-in did not return a session.")
        self.session = session
        return session

    def refresh(self) -> CloudSession:
        if self.session is None or not self.session.refresh_token:
            raise CloudError("Sign in again.")
        payload = self._auth(
            "/auth/v1/token?grant_type=refresh_token",
            {"refresh_token": self.session.refresh_token},
        )
        session = self._session_from_auth(payload, fallback_email=self.session.email)
        if session is None:
            raise CloudError("Sign in again.")
        self.session = session
        return session

    def sign_out(self) -> None:
        if self.session and self.session.access_token:
            try:
                self._request("POST", "/auth/v1/logout", token=self.session.access_token)
            except CloudError:
                pass
        self.session = None

    def delete_remote_document(self) -> None:
        session = self._require_session()
        query = urllib.parse.urlencode({"user_id": f"eq.{session.user_id}"})
        self._request(
            "DELETE",
            f"/rest/v1/{TABLE}?{query}",
            token=session.access_token,
            extra_headers={"Prefer": "return=minimal"},
        )

    def fetch_document(self) -> BudgetDocument | None:
        session = self._require_session()
        query = urllib.parse.urlencode(
            {"user_id": f"eq.{session.user_id}", "select": "payload,updated_at"}
        )
        raw = self._request("GET", f"/rest/v1/{TABLE}?{query}", token=session.access_token)
        rows = json.loads(raw.decode("utf-8") or "[]")
        if not isinstance(rows, list) or not rows:
            return None
        payload = rows[0].get("payload") if isinstance(rows[0], dict) else None
        if not isinstance(payload, dict):
            raise CloudError("The cloud copy could not be read.")
        try:
            return parse_budget_payload(payload)
        except Exception as exc:
            raise CloudError("The cloud copy could not be read.") from exc

    def push_document(self, document: BudgetDocument) -> None:
        session = self._require_session()
        body = {
            "user_id": session.user_id,
            "payload": document_payload(document),
        }
        self._request(
            "POST",
            f"/rest/v1/{TABLE}",
            token=session.access_token,
            payload=body,
            extra_headers={
                "Prefer": "resolution=merge-duplicates,return=minimal",
            },
        )

    def _require_session(self) -> CloudSession:
        if self.session is None:
            raise CloudError("Sign in to sync.")
        if not self.session.access_token:
            return self.refresh()
        return self.session

    def _session_from_auth(self, payload: dict, *, fallback_email: str) -> CloudSession | None:
        access = str(payload.get("access_token") or "")
        refresh = str(payload.get("refresh_token") or "")
        user = payload.get("user") if isinstance(payload.get("user"), dict) else {}
        user_id = str(user.get("id") or payload.get("user_id") or "")
        email = str(user.get("email") or fallback_email)
        if not access or not refresh or not user_id:
            return None
        session = CloudSession(
            email=email,
            user_id=user_id,
            access_token=access,
            refresh_token=refresh,
        )
        self.session = session
        return session

    def _auth(self, path: str, payload: dict) -> dict:
        raw = self._request("POST", path, payload=payload)
        try:
            data = json.loads(raw.decode("utf-8") or "{}")
        except json.JSONDecodeError as exc:
            raise CloudError("Cloud sign-in failed.") from exc
        if not isinstance(data, dict):
            raise CloudError("Cloud sign-in failed.")
        if data.get("error") or data.get("error_description") or data.get("msg"):
            raise CloudError("Cloud sign-in failed.")
        return data

    def _request(
        self,
        method: str,
        path: str,
        *,
        token: str | None = None,
        payload: dict | None = None,
        extra_headers: dict[str, str] | None = None,
    ) -> bytes:
        headers = {
            "apikey": self.config.anon_key,
            "Authorization": f"Bearer {token or self.config.anon_key}",
            "Content-Type": "application/json",
        }
        if extra_headers:
            headers.update(extra_headers)
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            self.config.url + path,
            data=data,
            headers=headers,
            method=method,
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            raise CloudError("The cloud request failed.") from exc
        except urllib.error.URLError as exc:
            raise CloudError("Could not reach the cloud.") from exc


def _looks_like_service_role(key: str) -> bool:
    parts = key.split(".")
    if len(parts) != 3:
        return "service_role" in key
    try:
        import base64

        padded = parts[1] + "=" * (-len(parts[1]) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")))
    except Exception:
        return False
    return isinstance(payload, dict) and payload.get("role") == "service_role"
