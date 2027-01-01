#!/usr/bin/env python3
"""Write a sample Budget Animal store for Play screenshots.

The demo month is December 2026. Last night is 28 December. Counters stay off.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "budget-animal"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from budget_animal.models import RecurringExpense, Settings, default_categories, new_expense
from budget_animal.repository import BudgetDocument, document_payload


def _expense(
    expense_id: str,
    cents: int,
    category_id: str,
    night: date,
    hour: int,
    note: str = "",
):
    created = datetime(night.year, night.month, night.day, hour, 10, tzinfo=timezone.utc)
    return new_expense(
        amount_cents=cents,
        category_id=category_id,
        note=note,
        created_at=created,
        night_date=night,
        expense_id=expense_id,
    )


def demo_document(*, language: str) -> BudgetDocument:
    expenses = [
        _expense("n1", 1500, "drinks", date(2026, 12, 28), 22, "bar"),
        _expense("n2", 1000, "drinks", date(2026, 12, 28), 23),
        _expense("n3", 1200, "entry", date(2026, 12, 28), 21, "door"),
        new_expense(
            amount_cents=800,
            category_id="taxi",
            note="",
            created_at=datetime(2026, 12, 29, 2, 10, tzinfo=timezone.utc),
            night_date=date(2026, 12, 28),
            expense_id="n4",
        ),
        _expense("n5", 2000, "drinks", date(2026, 12, 20), 23),
        new_expense(
            amount_cents=1000,
            category_id="taxi",
            created_at=datetime(2026, 12, 21, 1, 10, tzinfo=timezone.utc),
            night_date=date(2026, 12, 20),
            expense_id="n6",
        ),
        _expense("d1", 1800, "food", date(2026, 12, 27), 13, "lunch"),
        _expense("d2", 4200, "food", date(2026, 12, 14), 18, "groceries"),
        _expense("d3", 900, "other", date(2026, 12, 10), 16),
        _expense("d4", 2500, "other", date(2026, 12, 3), 11, "phone"),
        _expense("p1", 1600, "food", date(2026, 11, 22), 19),
        _expense("p2", 1400, "drinks", date(2026, 11, 21), 22),
    ]
    settings = Settings(
        night_limit_cents=5000,
        month_limit_cents=30000,
        comment_language=language,
        notifications_enabled=True,
        onboarding_completed=True,
        updated_at="2026-12-29T18:00:00Z",
    )
    return BudgetDocument(
        categories=default_categories(),
        expenses=expenses,
        settings=settings,
        night_plans=[],
        recurring=[
            RecurringExpense("r1", "Phone", 2500, "other", "", None, "2026-12-01T00:00:00Z"),
            RecurringExpense(
                "r2",
                "Transit pass",
                3000,
                "other",
                "",
                "2026-12",
                "2026-12-01T00:00:00Z",
            ),
        ],
    )


def write_store(path: Path, *, language: str, theme: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = document_payload(demo_document(language=language))
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    prefs = path.with_name(path.name + ".ui.json")
    prefs.write_text(
        json.dumps({"language": language, "theme": theme}, indent=2) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True, help="Path to expenses.json")
    parser.add_argument("--language", choices=("en", "el"), default="en")
    parser.add_argument("--theme", choices=("light", "dark"), default="light")
    args = parser.parse_args()
    write_store(Path(args.store), language=args.language, theme=args.theme)
    print(f"wrote {args.store}")


if __name__ == "__main__":
    main()
