"""App Store readiness: icon, privacy manifest, packaging, copy, onboarding, PIN reset."""

from __future__ import annotations

import plistlib
import tomllib
from pathlib import Path

from PIL import Image

from budget_animal.comments import EL_COMMENTS, EN_COMMENTS
from budget_animal.i18n import STRINGS
from budget_animal.models import Settings, default_settings, new_expense
from budget_animal.onboarding import should_show_onboarding
from budget_animal.pin import PinStore
from budget_animal.privacy import confirmation_matches
from datetime import date, datetime, timezone

ROOT = Path(__file__).resolve().parents[1]


def test_app_icon_is_opaque_1024_rgb():
    path = ROOT / "assets" / "icon.png"
    assert path.exists()
    image = Image.open(path)
    assert image.size == (1024, 1024)
    assert image.mode == "RGB"
    assert "A" not in image.getbands()


def test_privacy_manifest_declares_no_tracking_and_required_reasons():
    path = ROOT / "ios" / "PrivacyInfo.xcprivacy"
    payload = plistlib.loads(path.read_bytes())
    assert payload["NSPrivacyTracking"] is False
    assert payload["NSPrivacyCollectedDataTypes"] == []
    assert payload["NSPrivacyTrackingDomains"] == []
    reasons = {
        item["NSPrivacyAccessedAPIType"]: item["NSPrivacyAccessedAPITypeReasons"]
        for item in payload["NSPrivacyAccessedAPITypes"]
    }
    assert "C617.1" in reasons["NSPrivacyAccessedAPICategoryFileTimestamp"]
    assert "CA92.1" in reasons["NSPrivacyAccessedAPICategoryUserDefaults"]


def test_pyproject_has_ios_privacy_keys():
    payload = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    info = payload["tool"]["flet"]["ios"]["info"]
    assert info["ITSAppUsesNonExemptEncryption"] is False
    assert "NSPhotoLibraryAddUsageDescription" in info
    assert payload["tool"]["flet"]["ios"]["export_method"] == "app-store"
    assert payload["tool"]["flet"]["org"] == "com.budgetanimal"


def test_ui_copy_has_no_android_todo_or_encouragement():
    blob = " ".join(
        list(STRINGS["en"].values())
        + list(STRINGS["el"].values())
        + list(EN_COMMENTS)
        + list(EL_COMMENTS)
    )
    folded = blob.casefold()
    assert "android" not in folded
    assert "todo" not in folded
    assert "lorem" not in folded
    assert "drink more" not in folded
    assert "another round" not in folded
    assert STRINGS["en"]["drinks_logged"] == "Drinks logged"
    assert STRINGS["el"]["drinks_logged"] == "Καταγεγραμμένα ποτά"
    assert "18+" in STRINGS["en"]["responsible_use"]
    assert "18+" in STRINGS["el"]["responsible_use"]


def test_onboarding_skips_when_completed_or_expenses_exist():
    fresh = default_settings()
    assert should_show_onboarding(fresh, []) is True
    done = Settings(None, None, onboarding_completed=True)
    assert should_show_onboarding(done, []) is False
    expense = new_expense(
        amount_cents=500,
        category_id="food",
        night_date=date(2026, 12, 21),
        created_at=datetime(2026, 12, 21, 12, tzinfo=timezone.utc),
        expense_id="seed",
    )
    assert should_show_onboarding(fresh, [expense]) is False


def test_forgot_pin_wipe_requires_typed_confirmation(tmp_path: Path):
    store = PinStore(tmp_path / "expenses.json")
    store.set_pin("2468")
    assert store.enabled() is True
    assert confirmation_matches("nope") is False
    assert confirmation_matches("DELETE") is True
    store.clear()
    assert store.enabled() is False
