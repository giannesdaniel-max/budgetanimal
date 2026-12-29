"""Keyword rules that suggest a category from a bank-statement description.

Rules live beside the expense store, not inside it, so a JSON backup stays
the same shape. Matching is a case-insensitive substring of the description.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from budget_animal.errors import ExpenseError
from budget_animal.sanitize import sanitize_text
from budget_animal.storage import atomic_write_bytes, restrict_file

MAX_KEYWORD = 40
MAX_RULES = 40

# Daily hints assign Food. Night-out hints only suggest a category; the row
# stays daily until the person marks it as night.
DEFAULT_RULES: tuple[tuple[str, str], ...] = (
    ("supermarket", "food"),
    ("grocery", "food"),
    ("lidl", "food"),
    ("sklavenitis", "food"),
    ("ab vassilopoulos", "food"),
    ("food", "food"),
    ("cafe", "food"),
    ("coffee", "food"),
    ("restaurant", "food"),
    ("εστιατόριο", "food"),
    ("σούπερ", "food"),
    ("σουπερ", "food"),
    ("καφέ", "food"),
    ("καφε", "food"),
    ("taxi", "taxi"),
    ("uber", "taxi"),
    ("cab", "taxi"),
    ("ταξί", "taxi"),
    ("ταξι", "taxi"),
    ("bar", "drinks"),
    ("club", "drinks"),
    ("drink", "drinks"),
    ("cocktail", "drinks"),
    ("ποτό", "drinks"),
    ("ποτο", "drinks"),
)


@dataclass(frozen=True, slots=True)
class CategoryRule:
    keyword: str
    category_id: str

    def to_dict(self) -> dict[str, str]:
        return {"keyword": self.keyword, "category_id": self.category_id}


def import_rules_path(store_path: Path) -> Path:
    return Path(store_path).with_name(Path(store_path).name + ".import-rules.json")


def default_rules() -> list[CategoryRule]:
    return [CategoryRule(keyword, category_id) for keyword, category_id in DEFAULT_RULES]


def new_rule(keyword: str, category_id: str) -> CategoryRule:
    cleaned = sanitize_text(
        keyword,
        max_length=MAX_KEYWORD,
        empty_error="Give the rule a short keyword.",
    )
    if not isinstance(category_id, str) or not category_id.strip():
        raise ExpenseError("Pick a category.")
    return CategoryRule(keyword=cleaned, category_id=category_id.strip())


def match_rule(description: str, rules: list[CategoryRule]) -> CategoryRule | None:
    folded = (description or "").casefold()
    if not folded:
        return None
    # Longer keywords win so "ab vassilopoulos" beats a shorter accidental hit.
    ordered = sorted(rules, key=lambda rule: len(rule.keyword), reverse=True)
    for rule in ordered:
        if rule.keyword.casefold() in folded:
            return rule
    return None


def load_rules(store_path: Path) -> list[CategoryRule]:
    path = import_rules_path(store_path)
    if not path.exists():
        return default_rules()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default_rules()
    raw_rules = payload.get("rules") if isinstance(payload, dict) else payload
    if not isinstance(raw_rules, list):
        return default_rules()
    loaded: list[CategoryRule] = []
    for item in raw_rules:
        if not isinstance(item, dict):
            continue
        try:
            loaded.append(new_rule(str(item.get("keyword", "")), str(item.get("category_id", ""))))
        except ExpenseError:
            continue
        if len(loaded) >= MAX_RULES:
            break
    return loaded


def save_rules(store_path: Path, rules: list[CategoryRule]) -> None:
    cleaned: list[CategoryRule] = []
    seen: set[str] = set()
    for rule in rules:
        item = new_rule(rule.keyword, rule.category_id)
        key = item.keyword.casefold()
        if key in seen:
            continue
        seen.add(key)
        cleaned.append(item)
        if len(cleaned) >= MAX_RULES:
            break
    path = import_rules_path(store_path)
    blob = json.dumps({"rules": [item.to_dict() for item in cleaned]}, indent=2, ensure_ascii=False) + "\n"
    atomic_write_bytes(path, blob.encode("utf-8"))
    restrict_file(path)


def delete_rules(store_path: Path) -> None:
    path = import_rules_path(store_path)
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass
