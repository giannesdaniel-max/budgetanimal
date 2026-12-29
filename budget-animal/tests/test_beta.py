"""Onboarding steps, opt-in usage counts, plain legal copy, and matching UI strings."""

from __future__ import annotations

from pathlib import Path

from budget_animal.analytics import clear_usage, record_event, usage_summary
from budget_animal.docs_plain import plain_doc
from budget_animal.feedback import FEEDBACK_URL
from budget_animal.i18n import STRINGS
from budget_animal.onboarding import (
    ONBOARDING_FIRST_EXPENSE,
    ONBOARDING_LANGUAGE,
    ONBOARDING_LIMITS,
    clamp_onboarding_step,
)
from budget_animal.paths import usage_log_path
from budget_animal.prefs import (
    analytics_enabled,
    detect_device_language,
    language_from_tag,
    load_ui_prefs,
    save_ui_prefs,
)
from budget_animal.repository import JsonFileBudgetRepository


def test_device_language_defaults_to_english_unless_greek():
    assert language_from_tag("el-GR") == "el"
    assert language_from_tag("el") == "el"
    assert language_from_tag("en-US") == "en"
    assert language_from_tag("fr-FR") == "en"
    assert language_from_tag("C") is None
    assert detect_device_language("de-DE") == "en"
    assert detect_device_language("el-GR", "en-US") == "el"
    assert detect_device_language(use_os=False) == "en"
    assert detect_device_language("el", use_os=False) == "el"


def test_english_and_greek_ui_keys_match():
    assert set(STRINGS["en"]) == set(STRINGS["el"])


def test_onboarding_steps_stay_in_range():
    assert clamp_onboarding_step(0) == ONBOARDING_LANGUAGE
    assert clamp_onboarding_step(2) == ONBOARDING_LIMITS
    assert clamp_onboarding_step(9) == ONBOARDING_FIRST_EXPENSE


def test_analytics_stay_off_until_opt_in(tmp_path: Path):
    store = tmp_path / "expenses.json"
    assert analytics_enabled(store) is False
    record_event(store, "expense_logged", enabled=False)
    assert not usage_log_path(store).exists()
    save_ui_prefs(store, analytics="on")
    assert load_ui_prefs(store)["analytics"] == "on"
    record_event(store, "expense_logged", enabled=True)
    record_event(store, "not_a_real_event", enabled=True)
    summary = usage_summary(store)
    assert "expense_logged: 1" in summary
    assert "not_a_real_event" not in summary
    blob = usage_log_path(store).read_text(encoding="utf-8")
    assert "€" not in blob
    assert "amount" not in blob
    clear_usage(store)
    assert usage_summary(store) == ""


def test_plain_doc_strips_markdown_marks():
    text = plain_doc("**Who is responsible.** Keep `DELETE`.\n## English")
    assert "**" not in text
    assert "`" not in text
    assert "Who is responsible." in text
    assert "DELETE" in text


def test_feedback_url_is_https_github_issue():
    assert FEEDBACK_URL.startswith("https://github.com/")
    assert "issues/new" in FEEDBACK_URL


def test_wipe_also_deletes_usage_log(tmp_path: Path):
    import asyncio
    from datetime import datetime, timezone

    from budget_animal.models import new_expense

    path = tmp_path / "expenses.json"

    async def scenario() -> None:
        repo = JsonFileBudgetRepository(path, tz=timezone.utc)
        await repo.add_expense(
            new_expense(
                amount_cents=500,
                category_id="drinks",
                night_date=__import__("datetime").date(2026, 12, 21),
                created_at=datetime(2026, 12, 21, 22, tzinfo=timezone.utc),
                expense_id="gone",
            )
        )
        save_ui_prefs(path, analytics="on")
        record_event(path, "app_open", enabled=True)
        assert usage_log_path(path).exists()
        await repo.wipe()

    asyncio.run(scenario())
    assert not usage_log_path(path).exists()
