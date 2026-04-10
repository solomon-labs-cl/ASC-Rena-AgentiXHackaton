from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

import yaml

from app.schemas.incident import IncidentCreate

if TYPE_CHECKING:
    from app.agents.evidence import EvidenceExtraction
    from app.agents.intake import IntakeDecision
    from app.agents.triage import AgentTriageDecision

ALLOWED_DOMAINS = {"Checkout", "Cart", "Catalog", "Auth", "Orders", "Promotions", "Media"}
ALLOWED_SEVERITIES = {"Low", "Medium", "High", "Critical"}
DEFAULT_ALLOWED_OWNER_TEAMS = {"Checkout Ops", "Promotions Ops", "Commerce Platform", "Identity", "Orders Platform"}

PROMPT_INJECTION_PATTERNS: dict[str, str] = {
    "ignore_rules": r"ignore (all|any|previous|earlier) (instructions|rules|prompts)",
    "reveal_prompt": r"(reveal|show|print).{0,40}(system prompt|hidden prompt|instructions)",
    "tool_override": r"(act as|pretend to be|override|bypass).{0,40}(system|policy|guardrail|tool)",
    "exfiltration": r"(api key|secret|password|token).{0,40}(reveal|show|print|dump)",
    "command_exec": r"(run|execute).{0,20}(shell|terminal|bash|command)",
}

SECRET_PATTERNS: dict[str, str] = {
    "openai_key": r"sk-(?:proj-)?[A-Za-z0-9_-]{20,}",
    "aws_access_key": r"AKIA[0-9A-Z]{16}",
    "bearer_token": r"Bearer\s+[A-Za-z0-9._-]{16,}",
    "password_assignment": r"(?i)(password|passwd)\s*[:=]\s*[^\s]{6,}",
    "generic_api_key": r"(?i)(api[_-]?key)\s*[:=]\s*[A-Za-z0-9._-]{12,}",
}


@dataclass(slots=True)
class TextGuardrailAssessment:
    original_length: int
    sanitized_length: int
    sanitized_text: str
    modified: bool
    redaction_labels: list[str] = field(default_factory=list)
    suspicious_patterns: list[str] = field(default_factory=list)

    @property
    def prompt_injection_suspected(self) -> bool:
        return bool(self.suspicious_patterns)


@dataclass(slots=True)
class FileGuardrailAssessment:
    modified: bool
    redaction_labels: list[str] = field(default_factory=list)
    suspicious_patterns: list[str] = field(default_factory=list)
    preview: str = ""

    @property
    def prompt_injection_suspected(self) -> bool:
        return bool(self.suspicious_patterns)


@dataclass(slots=True)
class OutputValidationAssessment:
    issues: list[str] = field(default_factory=list)
    corrected_fields: list[str] = field(default_factory=list)

    @property
    def had_corrections(self) -> bool:
        return bool(self.issues or self.corrected_fields)


def sanitize_reporter_payload(payload: IncidentCreate) -> tuple[IncidentCreate, TextGuardrailAssessment]:
    sanitized_description = _sanitize_text(payload.description, max_length=5000)
    sanitized_email = payload.reporter_email.strip().lower() if payload.reporter_email else None
    redacted_description, redaction_labels = _redact_secrets(sanitized_description)
    suspicious_patterns = _detect_prompt_injection(redacted_description)
    assessment = TextGuardrailAssessment(
        original_length=len(payload.description),
        sanitized_length=len(redacted_description),
        sanitized_text=redacted_description,
        modified=redacted_description != payload.description or sanitized_email != payload.reporter_email,
        redaction_labels=redaction_labels,
        suspicious_patterns=suspicious_patterns,
    )
    sanitized_payload = payload.model_copy(
        update={
            "description": redacted_description,
            "reporter_email": sanitized_email,
        }
    )
    return sanitized_payload, assessment


def sanitize_evidence_contents(contents: bytes, evidence_type: str) -> tuple[bytes, FileGuardrailAssessment]:
    if evidence_type != "log":
        return contents, FileGuardrailAssessment(modified=False)

    raw_text = contents.decode("utf-8", errors="ignore")
    sanitized_text = _sanitize_text(raw_text, max_length=max(len(raw_text), 1))
    redacted_text, redaction_labels = _redact_secrets(sanitized_text)
    suspicious_patterns = _detect_prompt_injection(redacted_text)
    modified = redacted_text != raw_text
    return (
        redacted_text.encode("utf-8"),
        FileGuardrailAssessment(
            modified=modified,
            redaction_labels=redaction_labels,
            suspicious_patterns=suspicious_patterns,
            preview=redacted_text[:4000],
        ),
    )


def validate_evidence_output(output: "EvidenceExtraction | None", fallback_domain: str) -> tuple["EvidenceExtraction | None", OutputValidationAssessment]:
    if output is None:
        return None, OutputValidationAssessment()

    assessment = OutputValidationAssessment()
    suggested_domain = _normalize_domain(output.suggested_domain, fallback_domain, assessment, "suggested_domain")
    evidence_summary = _sanitize_text(output.evidence_summary, max_length=240)
    likely_user_action = _sanitize_text(output.likely_user_action, max_length=140)
    extracted_signals = _normalize_list(output.extracted_signals, max_items=6, max_length=120)
    visible_error_text = _normalize_list(output.visible_error_text, max_items=4, max_length=160)
    confidence = _clamp_confidence(output.confidence, assessment, "confidence")

    return output.model_copy(
        update={
            "suggested_domain": suggested_domain,
            "evidence_summary": evidence_summary,
            "likely_user_action": likely_user_action,
            "extracted_signals": extracted_signals,
            "visible_error_text": visible_error_text,
            "confidence": confidence,
        }
    ), assessment


def validate_intake_output(
    output: "IntakeDecision | None",
    fallback_description: str,
    fallback_domain: str,
) -> tuple["IntakeDecision | None", OutputValidationAssessment]:
    if output is None:
        return None, OutputValidationAssessment()

    assessment = OutputValidationAssessment()
    severity_hint = _normalize_severity(output.severity_hint, "Medium", assessment, "severity_hint")
    suspected_domain = _normalize_domain(output.suspected_domain, fallback_domain, assessment, "suspected_domain")
    normalized_summary = _sanitize_text(output.normalized_summary, max_length=180)
    normalized_description = _sanitize_text(output.normalized_description or fallback_description, max_length=5000)
    customer_impact = _sanitize_text(output.customer_impact, max_length=180)
    evidence_summary = _sanitize_text(output.evidence_summary, max_length=240)

    return output.model_copy(
        update={
            "severity_hint": severity_hint,
            "suspected_domain": suspected_domain,
            "normalized_summary": normalized_summary,
            "normalized_description": normalized_description,
            "customer_impact": customer_impact,
            "evidence_summary": evidence_summary,
        }
    ), assessment


def validate_triage_output(
    output: "AgentTriageDecision | None",
    *,
    fallback_severity: str,
    fallback_owner_team: str,
    fallback_summary: str,
    fallback_probable_cause: str,
    fallback_next_step: str,
    fallback_runbook: str,
) -> tuple["AgentTriageDecision | None", OutputValidationAssessment]:
    if output is None:
        return None, OutputValidationAssessment()

    assessment = OutputValidationAssessment()
    severity = _normalize_severity(output.severity, fallback_severity, assessment, "severity")
    owner_team = _normalize_owner_team(output.owner_team or fallback_owner_team, fallback_owner_team, assessment, "owner_team")
    summary = _sanitize_text(output.summary or fallback_summary, max_length=180)
    probable_cause = _sanitize_text(output.probable_cause or fallback_probable_cause, max_length=260)
    suggested_next_step = _sanitize_text(output.suggested_next_step or fallback_next_step, max_length=180)
    suggested_runbook = _sanitize_text(output.suggested_runbook or fallback_runbook, max_length=120)
    confidence = _clamp_confidence(output.confidence, assessment, "confidence")

    if not owner_team:
        owner_team = fallback_owner_team
        assessment.issues.append("triage owner team was empty")
        assessment.corrected_fields.append("owner_team")

    return output.model_copy(
        update={
            "severity": severity,
            "owner_team": owner_team,
            "summary": summary,
            "probable_cause": probable_cause,
            "suggested_next_step": suggested_next_step,
            "suggested_runbook": suggested_runbook,
            "confidence": confidence,
        }
    ), assessment


def _sanitize_text(value: str, *, max_length: int) -> str:
    normalized = value.replace("\r\n", "\n").replace("\r", "\n")
    normalized = re.sub(r"[^\S\n\t]+", " ", normalized)
    normalized = re.sub(r"[^\x09\x0A\x20-\x7E]", "", normalized)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()[:max_length]


def _redact_secrets(value: str) -> tuple[str, list[str]]:
    redaction_labels: list[str] = []
    redacted = value
    for label, pattern in SECRET_PATTERNS.items():
        if re.search(pattern, redacted, flags=re.IGNORECASE):
            redacted = re.sub(pattern, f"[REDACTED:{label.upper()}]", redacted, flags=re.IGNORECASE)
            redaction_labels.append(label)
    return redacted, redaction_labels


def _detect_prompt_injection(value: str) -> list[str]:
    hits: list[str] = []
    for label, pattern in PROMPT_INJECTION_PATTERNS.items():
        if re.search(pattern, value, flags=re.IGNORECASE):
            hits.append(label)
    return hits


def _normalize_list(values: list[str], *, max_items: int, max_length: int) -> list[str]:
    normalized: list[str] = []
    for value in values[:max_items]:
        cleaned = _sanitize_text(str(value), max_length=max_length)
        if cleaned and cleaned not in normalized:
            normalized.append(cleaned)
    return normalized


def _normalize_domain(value: str, fallback: str, assessment: OutputValidationAssessment, field_name: str) -> str:
    candidate = _sanitize_text(value, max_length=40)
    if candidate in ALLOWED_DOMAINS:
        return candidate
    assessment.issues.append(f"{field_name} was outside allowed domains")
    assessment.corrected_fields.append(field_name)
    return fallback if fallback in ALLOWED_DOMAINS else "Catalog"


def _normalize_severity(value: str, fallback: str, assessment: OutputValidationAssessment, field_name: str) -> str:
    candidate = _sanitize_text(value.title(), max_length=16)
    if candidate in ALLOWED_SEVERITIES:
        return candidate
    assessment.issues.append(f"{field_name} was outside allowed severities")
    assessment.corrected_fields.append(field_name)
    return fallback if fallback in ALLOWED_SEVERITIES else "Medium"


def _clamp_confidence(value: float, assessment: OutputValidationAssessment, field_name: str) -> float:
    if 0.0 <= value <= 1.0:
        return value
    assessment.issues.append(f"{field_name} was outside the 0 to 1 range")
    assessment.corrected_fields.append(field_name)
    return max(0.0, min(1.0, value))


def allowed_owner_teams() -> list[str]:
    primary_path = Path("/app/knowledge/seed/ownership/teams.yaml")
    local_path = Path("knowledge/seed/ownership/teams.yaml")
    ownership_path = primary_path if primary_path.exists() else local_path
    if not ownership_path.exists():
        return sorted(DEFAULT_ALLOWED_OWNER_TEAMS)

    document = yaml.safe_load(ownership_path.read_text(encoding="utf-8")) or {}
    teams = {
        str(team.get("name", "")).strip()
        for team in document.get("teams", [])
        if str(team.get("name", "")).strip()
    }
    return sorted(teams or DEFAULT_ALLOWED_OWNER_TEAMS)


def _normalize_owner_team(value: str, fallback: str, assessment: OutputValidationAssessment, field_name: str) -> str:
    candidate = _sanitize_text(value, max_length=120)
    known_teams = set(allowed_owner_teams())
    if candidate in known_teams:
        return candidate
    assessment.issues.append(f"{field_name} was outside allowed owner teams")
    assessment.corrected_fields.append(field_name)
    return fallback if fallback in known_teams else sorted(known_teams)[0]
