from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4
import re

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.agents.support import maybe_run_support_agent
from app.schemas.incident import IncidentCreate
from app.schemas.support import SupportChatResponse, SupportConversationTurn
from app.services.support_config import retrieve_support_context
from app.services.files import persist_attachment_bytes, sha256_hex
from app.services.runtime import persist_evidence, run_seed_triage
from app.services.support_issues import (
    create_support_issue,
    extract_issue_reference,
    generate_issue_key,
    get_latest_support_issue_by_reporter,
    get_support_issue_by_reference,
    hydrate_issue_tags,
)


SHORTCUT_DEFAULTS: dict[str, dict[str, str]] = {
    "checkout_failed": {
        "message": "Checkout failed before the order completed.",
        "area": "Checkout",
        "service": "checkout-api",
        "severity": "High",
        "source": "Customer report",
        "environment": "Production",
    },
    "order_issue": {
        "message": "The order confirmation does not match the payment result.",
        "area": "Orders",
        "service": "orders-service",
        "severity": "High",
        "source": "Customer report",
        "environment": "Production",
    },
    "catalog_issue": {
        "message": "A product page is broken and key content is not rendering.",
        "area": "Catalog",
        "service": "catalog-api",
        "severity": "Medium",
        "source": "Customer report",
        "environment": "Production",
    },
    "create_issue": {
        "message": "Create a new support issue from this request.",
        "area": "Checkout",
        "service": "checkout-api",
        "severity": "High",
        "source": "Customer report",
        "environment": "Production",
    },
    "track_issue": {
        "message": "Check the latest status for my support issue.",
        "area": "Orders",
        "service": "orders-service",
        "severity": "Medium",
        "source": "Customer report",
        "environment": "Production",
    },
}

STATUS_KEYWORDS = {
    "status",
    "track",
    "tracking",
    "update",
    "updates",
    "follow",
    "progress",
    "where",
    "check",
}

GREETING_KEYWORDS = {
    "hello",
    "hi",
    "hey",
    "good morning",
    "good afternoon",
    "good evening",
    "need help",
    "help",
}

ISSUE_KEYWORDS = {
    "failed",
    "broken",
    "error",
    "issue",
    "problem",
    "stuck",
    "charge",
    "payment",
    "checkout",
    "order",
    "missing",
    "duplicate",
    "timeout",
    "not working",
    "cannot",
    "can't",
}

OUT_OF_SCOPE_PATTERNS = (
    r"\b(weather|temperature|forecast)\b",
    r"\b(joke|poem|story|lyrics)\b",
    r"\b(recipe|cook|meal plan)\b",
    r"\b(homework|exam|assignment|essay)\b",
    r"\b(translate|translation)\b",
    r"\b(write code|debug code|python script|javascript)\b",
    r"\b(marketing plan|business plan|sales copy)\b",
    r"\b(stock price|crypto|bitcoin|investment advice)\b",
    r"\b(travel plan|flight|hotel)\b",
)

EMAIL_PATTERN = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
PHONE_PATTERN = re.compile(r"(?:\+?\d[\d\s().-]{7,}\d)")
ORDER_PATTERN = re.compile(
    r"\b(?:order(?:\s*(?:number|no|#))?[:\s-]*|ord[-\s]*)?([A-Z]{2,5}-?\d{3,}|\d{5,})\b",
    re.IGNORECASE,
)


def _fallback_area(shortcut: str | None) -> str:
    return SHORTCUT_DEFAULTS.get(shortcut or "", {}).get("area", "Checkout")


def _fallback_service(shortcut: str | None, affected_area: str) -> str:
    explicit = SHORTCUT_DEFAULTS.get(shortcut or "", {}).get("service")
    if explicit:
        return explicit
    return {
        "Checkout": "checkout-api",
        "Cart": "cart-web",
        "Catalog": "catalog-api",
        "Auth": "identity-service",
        "Orders": "orders-service",
        "Promotions": "promotions-engine",
        "Media": "media-cdn",
    }.get(affected_area, "checkout-api")


def _persist_text_evidence(incident_id: str, message: str) -> tuple[str, str, str, int, str, dict[str, object]]:
    evidence_bytes = message.encode("utf-8")
    evidence_name = "support-note.txt"
    _, stored_path = persist_attachment_bytes(incident_id, evidence_name, evidence_bytes)
    return (
        evidence_name,
        stored_path,
        "text/plain",
        len(evidence_bytes),
        sha256_hex(evidence_bytes),
        {
            "modified": False,
            "redaction_labels": [],
            "suspicious_patterns": [],
            "prompt_injection_suspected": False,
            "preview": message[:240],
        },
    )


def _looks_like_status_request(message: str, issue_reference: str | None) -> bool:
    normalized = message.lower()
    return bool(extract_issue_reference(message)) or any(
        f" {keyword} " in f" {normalized} " for keyword in STATUS_KEYWORDS
    )


def _looks_like_issue_request(message: str, history_text: str, has_attachment: bool) -> bool:
    normalized = f"{history_text} {message}".lower()
    return has_attachment or any(keyword in normalized for keyword in ISSUE_KEYWORDS)


def _looks_out_of_scope_request(message: str, history_text: str, has_attachment: bool, issue_reference: str | None) -> bool:
    if has_attachment or issue_reference:
        return False
    normalized = f"{history_text} {message}".lower()
    if any(keyword in normalized for keyword in ISSUE_KEYWORDS):
        return False
    if "order" in normalized or "checkout" in normalized or "product page" in normalized or "login" in normalized:
        return False
    return any(re.search(pattern, normalized, flags=re.IGNORECASE) for pattern in OUT_OF_SCOPE_PATTERNS)


def _looks_like_greeting(message: str) -> bool:
    normalized = re.sub(r"\s+", " ", message.lower()).strip(" .,!?:;")
    return normalized in GREETING_KEYWORDS


def _resolve_intent(
    *,
    shortcut: str | None,
    issue_reference: str | None,
    support_decision_intent: str | None,
    message: str,
    history_text: str,
    has_attachment: bool,
) -> str:
    if shortcut == "track_issue":
        return "check_status"
    if _looks_like_status_request(message, issue_reference):
        return "check_status"
    if support_decision_intent in {"create_issue", "check_status"}:
        return support_decision_intent
    if _looks_like_issue_request(message, history_text, has_attachment):
        return "create_issue"
    return "clarify"


def _history_text(history: list[SupportConversationTurn]) -> str:
    return " ".join(turn.content for turn in history[-8:])


def _needs_more_detail(
    *,
    message: str,
    shortcut: str | None,
    issue_reference: str | None,
    has_attachment: bool,
) -> bool:
    if issue_reference:
        return False
    if has_attachment:
        return False
    if shortcut:
        return False
    normalized = message.strip()
    if not normalized:
        return True
    if _looks_like_greeting(normalized):
        return False
    if _looks_like_issue_request(normalized, "", False):
        return False
    return len(normalized) < 12


def _collect_user_text(history: list[SupportConversationTurn], message: str) -> str:
    prior = " ".join(turn.content for turn in history if turn.role == "user")
    return f"{prior} {message}".strip()


def _build_conversation_transcript(
    history: list[SupportConversationTurn],
    current_user_message: str,
    assistant_message: str,
) -> str:
    lines: list[str] = []
    for turn in history:
        speaker = "User" if turn.role == "user" else "ASC"
        lines.append(f"{speaker}: {turn.content.strip()}")
    if current_user_message.strip():
        lines.append(f"User: {current_user_message.strip()}")
    if assistant_message.strip():
        lines.append(f"ASC: {assistant_message.strip()}")
    return "\n".join(lines).strip()


def _extract_email_from_text(text: str) -> str | None:
    match = EMAIL_PATTERN.search(text)
    return match.group(0).lower() if match else None


def _extract_order_reference(text: str) -> str | None:
    for match in ORDER_PATTERN.finditer(text):
        value = match.group(1)
        if value:
            return value.upper().replace(" ", "")
    return None


def _extract_phone_number(text: str) -> str | None:
    match = PHONE_PATTERN.search(text)
    if not match:
        return None
    digits = re.sub(r"\D", "", match.group(0))
    if len(digits) < 8:
        return None
    return match.group(0).strip()


def _extract_problem_description(history: list[SupportConversationTurn], message: str) -> str | None:
    user_messages = [turn.content.strip() for turn in history if turn.role == "user" and turn.content.strip()]
    candidates = user_messages + [message.strip()]
    for candidate in reversed(candidates):
        lowered = candidate.lower()
        if len(candidate) < 12:
            continue
        if extract_issue_reference(candidate):
            continue
        sanitized = EMAIL_PATTERN.sub("", candidate)
        sanitized = PHONE_PATTERN.sub("", sanitized)
        order_reference = _extract_order_reference(sanitized)
        if order_reference:
            sanitized = re.sub(re.escape(order_reference), "", sanitized, flags=re.IGNORECASE)
        sanitized = re.sub(r"\b(?:my\s+email\s+is|email|order(?:\s*(?:number|no|#))?|ord[-\s]*)\b[:\s-]*", "", sanitized, flags=re.IGNORECASE)
        sanitized = re.sub(r"\b(?:my\s+phone\s+is|phone|telephone|mobile|cell)\b[:\s-]*", "", sanitized, flags=re.IGNORECASE)
        sanitized = re.sub(r"\s+", " ", sanitized).strip(" ,.-")
        if len(sanitized.split()) <= 2 and order_reference:
            continue
        if any(keyword in lowered for keyword in ISSUE_KEYWORDS):
            return sanitized or candidate
    return None


def _missing_issue_fields(
    *,
    problem_description: str | None,
    reporter_email: str | None,
    order_reference: str | None,
    phone_number: str | None = None,
    has_attachment: bool = False,
    message: str = "",
    history_text: str = "",
) -> list[str]:
    missing: list[str] = []
    if not reporter_email:
        missing.append("email")
    if not problem_description:
        missing.append("issue details")
    requires_order_reference = (
        not order_reference
        and not phone_number
        and not has_attachment
        and _looks_like_issue_request(message, history_text, has_attachment)
        and any(keyword in f"{history_text} {message}".lower() for keyword in {"order", "checkout", "payment"})
        and reporter_email is None
    )
    if requires_order_reference:
        missing.append("order number")
    return missing


def _has_sufficient_issue_context(
    *,
    problem_description: str | None,
    reporter_email: str | None,
    order_reference: str | None,
    phone_number: str | None,
    has_attachment: bool,
    shortcut: str | None,
    history_text: str,
    message: str,
) -> bool:
    if not problem_description:
        return False

    has_identifier = bool(reporter_email and order_reference)
    if not has_identifier and reporter_email and phone_number:
        has_identifier = True
    if not has_identifier and has_attachment and (reporter_email or order_reference or phone_number):
        has_identifier = True
    if not has_identifier and shortcut in {"checkout_failed", "order_issue", "catalog_issue", "create_issue"} and (reporter_email or order_reference or phone_number):
        has_identifier = True
    if not has_identifier and reporter_email and _looks_like_issue_request(message, history_text, has_attachment):
        has_identifier = True
    if not has_identifier and (reporter_email or order_reference or phone_number) and _looks_like_issue_request(message, history_text, has_attachment):
        has_identifier = True
    return has_identifier


def _clarification_message(missing_fields: list[str], has_history: bool) -> str:
    intro = "Hi, I'm ASC. " if not has_history else ""
    if not missing_fields:
        return f"{intro}Tell me what happened."
    if len(missing_fields) == 1:
        return f"{intro}Please share your {missing_fields[0]}."
    if len(missing_fields) == 2:
        return f"{intro}Please share your {missing_fields[0]} and {missing_fields[1]}."
    return f"{intro}Please share your email, order number, and what went wrong."


def _greeting_message(has_history: bool) -> str:
    return "Hi, how can I help today?" if not has_history else "Tell me what happened."


def _out_of_scope_message() -> str:
    return "I can only help with Luma Home orders, checkout, catalog, login, or issue status."


def _preferred_agent_message(candidate: str | None) -> str | None:
    if not candidate:
        return None
    normalized = re.sub(r"\s+", " ", candidate).strip()
    return normalized or None


def _strip_repeated_greeting(candidate: str | None, has_history: bool) -> str | None:
    normalized = _preferred_agent_message(candidate)
    if not normalized or not has_history:
        return normalized
    updated = re.sub(
        r"^(?:hi|hello|hey)(?:\s*,)?(?:\s+i['’]m\s+asc)?[.!—,:;\-\s]*",
        "",
        normalized,
        flags=re.IGNORECASE,
    ).strip()
    return updated or normalized


def _compose_status_message(
    *,
    issue_key: str,
    issue_status: str,
    owner_team: str | None,
    ticket_id: str | None,
    agent_message: str | None,
) -> str:
    normalized = _preferred_agent_message(agent_message)
    if normalized and "?" not in normalized and issue_key in normalized:
        message = normalized
    else:
        message = f"{issue_key} is {issue_status.lower()} with {owner_team or 'the assigned team'}."

    if ticket_id and ticket_id not in message:
        message += f" Ticket {ticket_id} remains active."
    return message


def _compose_issue_created_message(agent_message: str | None, issue_key: str) -> str:
    suffix = f" Issue created. Track {issue_key} here any time for the latest status."
    if not agent_message:
        return suffix.strip()
    if issue_key in agent_message:
        return agent_message
    if agent_message.endswith((".", "!", "?")):
        return f"{agent_message}{suffix}"
    return f"{agent_message}.{suffix}"


def handle_support_chat(
    *,
    db: Session,
    message: str,
    shortcut: str | None,
    reporter_email: str | None,
    issue_reference: str | None,
    evidence_type: str | None,
    evidence_file: UploadFile | None,
    history: list[SupportConversationTurn] | None,
) -> SupportChatResponse:
    resolved_message = message.strip() or SHORTCUT_DEFAULTS.get(shortcut or "", {}).get("message", "")
    history = history or []
    history_text = _history_text(history)
    context_documents = retrieve_support_context(resolved_message, history_text)
    retrieved_context = [
        {
            "title": document.title,
            "tags": document.tags,
            "snippet": document.snippet,
        }
        for document in context_documents
    ]
    conversation_text = _collect_user_text(history, resolved_message)
    extracted_email = _extract_email_from_text(conversation_text)
    normalized_email = (reporter_email.strip().lower() if reporter_email else None) or extracted_email
    phone_number = _extract_phone_number(conversation_text)
    order_reference = _extract_order_reference(conversation_text)
    problem_description = _extract_problem_description(history, resolved_message)
    latest_issue = get_latest_support_issue_by_reporter(db, normalized_email)
    explicit_reference = issue_reference or extract_issue_reference(resolved_message)
    reference_hint = explicit_reference or (latest_issue.issue_key if latest_issue is not None else None)
    support_run = maybe_run_support_agent(
        message=resolved_message or "Create a support issue.",
        shortcut=shortcut,
        issue_reference=explicit_reference,
        conversation_history=[{"role": turn.role, "content": turn.content} for turn in history[-8:]],
        known_reporter_email=normalized_email,
        known_order_reference=order_reference,
        known_problem_description=problem_description,
        retrieved_context=retrieved_context,
    )
    support_decision = support_run.output
    agent_message = _strip_repeated_greeting(
        support_decision.response_message if support_decision is not None else None
        ,
        bool(history),
    )
    intent = _resolve_intent(
        shortcut=shortcut,
        issue_reference=explicit_reference,
        support_decision_intent=support_decision.intent if support_decision else None,
        message=resolved_message,
        history_text=history_text,
        has_attachment=evidence_file is not None,
    )
    has_enough_context = _has_sufficient_issue_context(
        problem_description=problem_description,
        reporter_email=normalized_email,
        order_reference=order_reference,
        phone_number=phone_number,
        has_attachment=evidence_file is not None,
        shortcut=shortcut,
        history_text=history_text,
        message=resolved_message,
    )
    if intent != "check_status" and has_enough_context:
        intent = "create_issue"
    if _needs_more_detail(
        message=resolved_message,
        shortcut=shortcut,
        issue_reference=reference_hint,
        has_attachment=evidence_file is not None,
    ) and _missing_issue_fields(
        problem_description=problem_description,
        reporter_email=normalized_email,
        order_reference=order_reference,
        phone_number=phone_number,
        has_attachment=evidence_file is not None,
        message=resolved_message,
        history_text=history_text,
    ) and not has_enough_context:
        intent = "clarify"

    if intent == "check_status":
        issue = get_support_issue_by_reference(
            db,
            reference_hint or (support_decision.issue_reference if support_decision else None),
        )
        if issue is None:
            return SupportChatResponse(
                action="clarification",
                message="Share a tracking number like ISS-1234ABCD and I will check it.",
            )

        status_message = _compose_status_message(
            issue_key=issue.issue_key,
            issue_status=issue.status,
            owner_team=issue.owner_team,
            ticket_id=issue.ticket_id,
            agent_message=agent_message,
        )

        return SupportChatResponse(
            action="status_shared",
            message=status_message,
            issue_key=issue.issue_key,
            incident_id=issue.incident_id,
            ticket_id=issue.ticket_id,
            issue_status=issue.status,
            title=issue.title,
            severity=issue.severity,
            owner_team=issue.owner_team,
            created_at=issue.updated_at,
            related_tags=hydrate_issue_tags(issue),
        )

    if (intent == "clarify" and not has_enough_context) or not resolved_message:
        if _looks_out_of_scope_request(
            resolved_message,
            history_text,
            evidence_file is not None,
            reference_hint,
        ):
            return SupportChatResponse(
                action="clarification",
                message=_out_of_scope_message(),
            )
        missing_fields = _missing_issue_fields(
            problem_description=problem_description,
            reporter_email=normalized_email,
            order_reference=order_reference,
            phone_number=phone_number,
            has_attachment=evidence_file is not None,
            message=resolved_message,
            history_text=history_text,
        )
        if _looks_like_greeting(resolved_message) and not issue_reference and evidence_file is None and not history:
            message = agent_message or _greeting_message(bool(history))
        else:
            message = agent_message or _clarification_message(missing_fields, bool(history))
        return SupportChatResponse(
            action="clarification",
            message=message,
        )

    missing_fields = _missing_issue_fields(
        problem_description=problem_description,
        reporter_email=normalized_email,
        order_reference=order_reference,
        phone_number=phone_number,
        has_attachment=evidence_file is not None,
        message=resolved_message,
        history_text=history_text,
    )
    if intent == "create_issue" and missing_fields and not has_enough_context:
        return SupportChatResponse(
            action="clarification",
            message=agent_message or _clarification_message(missing_fields, bool(history)),
        )

    if intent == "clarify" and (has_enough_context or (not missing_fields and (
        evidence_file is not None or _looks_like_issue_request(resolved_message, history_text, evidence_file is not None)
    ))):
        intent = "create_issue"

    affected_area = (
        support_decision.affected_area
        if support_decision and support_decision.affected_area in {"Checkout", "Cart", "Catalog", "Auth", "Orders", "Promotions", "Media"}
        else _fallback_area(shortcut)
    )
    reported_severity = (
        support_decision.severity_hint
        if support_decision and support_decision.severity_hint in {"Low", "Medium", "High", "Critical"}
        else SHORTCUT_DEFAULTS.get(shortcut or "", {}).get("severity", "High")
    )
    affected_service = (
        support_decision.affected_service
        if support_decision and support_decision.affected_service
        else _fallback_service(shortcut, affected_area)
    )
    incident_id = f"INC-{uuid4().hex[:8].upper()}"
    issue_key = generate_issue_key()

    if evidence_file is not None:
        filename, stored_path, content_type, size_bytes, sha256, evidence_guardrail = persist_evidence(
            incident_id=incident_id,
            evidence_file=evidence_file,
            evidence_type=evidence_type or "image",
        )
        normalized_evidence_type = evidence_type or "image"
    else:
        filename, stored_path, content_type, size_bytes, sha256, evidence_guardrail = _persist_text_evidence(
            incident_id,
            resolved_message,
        )
        normalized_evidence_type = "log"

    incident_response = run_seed_triage(
        db=db,
        incident_id=incident_id,
        payload=IncidentCreate(
            title=support_decision.title if support_decision and support_decision.title else None,
            description=problem_description or resolved_message,
            affected_service=affected_service,
            affected_area=affected_area,
            reported_severity=reported_severity,
            source=SHORTCUT_DEFAULTS.get(shortcut or "", {}).get("source", "Customer report"),
            environment=SHORTCUT_DEFAULTS.get(shortcut or "", {}).get("environment", "Production"),
            notes=" | ".join(
                value
                for value in [
                    f"Order number: {order_reference}" if order_reference else "",
                    f"Phone: {phone_number}" if phone_number else "",
                ]
                if value
            )
            or None,
            evidence_type=normalized_evidence_type,
            reporter_email=normalized_email,
        ),
        evidence_filename=filename,
        stored_path=stored_path,
        content_type=content_type,
        size_bytes=size_bytes,
        sha256=sha256,
        evidence_guardrail=evidence_guardrail,
    )

    create_support_issue(
        db,
        issue_key=issue_key,
        incident_id=incident_response.incident_id,
        ticket_id=incident_response.ticket_id,
        title=incident_response.title,
        status="Triaged",
        severity=incident_response.severity,
        affected_area=affected_area,
        affected_service=affected_service,
        owner_team=incident_response.owner_team,
        reporter_email=normalized_email,
        source=SHORTCUT_DEFAULTS.get(shortcut or "", {}).get("source", "Customer report"),
        environment=SHORTCUT_DEFAULTS.get(shortcut or "", {}).get("environment", "Production"),
        summary=incident_response.summary,
        latest_customer_message=problem_description or resolved_message,
        latest_response=incident_response.suggested_next_step,
        attributes={
            "confidence": incident_response.confidence,
            "dispatch_status": incident_response.dispatch_status,
            "evidence_type": normalized_evidence_type,
            "suggested_runbook": incident_response.suggested_runbook,
            "automation_trigger": "conversation_context",
            "order_reference": order_reference,
            "reporter_email": normalized_email,
            "reporter_phone": phone_number,
            "conversation_transcript": _build_conversation_transcript(
                history,
                problem_description or resolved_message,
                f"Issue created. Track {issue_key} here any time for the latest status.",
            ),
        },
    )
    db.commit()

    return SupportChatResponse(
        action="issue_created",
        message=_compose_issue_created_message(agent_message, issue_key),
        issue_key=issue_key,
        incident_id=incident_response.incident_id,
        ticket_id=incident_response.ticket_id,
        issue_status="Triaged",
        title=incident_response.title,
        severity=incident_response.severity,
        owner_team=incident_response.owner_team,
        created_at=datetime.now(UTC),
        related_tags=support_decision.tags if support_decision else [],
    )
