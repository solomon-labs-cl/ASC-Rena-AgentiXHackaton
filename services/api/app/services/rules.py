from pathlib import Path
from typing import Any

import yaml


def _rules_path() -> Path:
    primary_path = Path("/app/configs/rules/bootstrap.yaml")
    local_path = Path("configs/rules/bootstrap.yaml")
    return primary_path if primary_path.exists() else local_path


def load_all_rules() -> list[dict[str, Any]]:
    rules_path = _rules_path()

    if not rules_path.exists():
        return []

    document = yaml.safe_load(rules_path.read_text()) or {}
    rules = document.get("rules", [])
    return [rule for rule in rules if isinstance(rule, dict) and rule.get("id")]


def save_all_rules(rules: list[dict[str, Any]]) -> None:
    rules_path = _rules_path()
    rules_path.parent.mkdir(parents=True, exist_ok=True)
    document = {"rules": rules}
    rules_path.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")


def load_bootstrap_rules() -> list[dict[str, Any]]:
    return [rule for rule in load_all_rules() if rule.get("enabled", False)]


def evaluate_rules(description: str, affected_area: str | None, has_evidence: bool) -> tuple[dict[str, Any], list[str]]:
    overrides: dict[str, Any] = {}
    applied_rules: list[str] = []
    normalized_description = description.lower()

    for rule in load_bootstrap_rules():
        when = rule.get("when", {})
        matched = True

        if when.get("domain") and when["domain"] != affected_area:
            matched = False

        indicators = when.get("indicators_any")
        if indicators and not any(indicator.lower() in normalized_description for indicator in indicators):
            matched = False

        min_description_length_lt = when.get("min_description_length_lt")
        if min_description_length_lt is not None and len(description) >= int(min_description_length_lt):
            matched = False

        if when.get("missing_evidence") is True and has_evidence:
            matched = False

        if not matched:
            continue

        applied_rules.append(str(rule.get("id")))
        overrides.update(rule.get("then", {}))

    return overrides, applied_rules
