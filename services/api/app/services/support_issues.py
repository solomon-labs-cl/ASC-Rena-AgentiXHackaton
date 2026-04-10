from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy.orm import Session

from app.models.support import SupportIssue

ISSUE_REFERENCE_PATTERN = re.compile(r"\b(?:ISS|OPS|INC)-[A-Z0-9]+\b", re.IGNORECASE)


def generate_issue_key() -> str:
    return f"ISS-{uuid4().hex[:8].upper()}"


def infer_issue_tags(
    *,
    affected_area: str | None,
    severity: str | None,
    owner_team: str | None,
    environment: str | None,
    source: str | None,
) -> list[str]:
    tags = [affected_area, severity, owner_team, environment, source]
    return [value for value in tags if value]


def create_support_issue(
    db: Session,
    *,
    issue_key: str,
    incident_id: str,
    ticket_id: str,
    title: str,
    status: str,
    severity: str | None,
    affected_area: str | None,
    affected_service: str | None,
    owner_team: str | None,
    reporter_email: str | None,
    source: str | None,
    environment: str | None,
    summary: str,
    latest_customer_message: str,
    latest_response: str,
    attributes: dict[str, str | float | bool | None],
) -> SupportIssue:
    created_at = datetime.now(UTC)
    issue = SupportIssue(
        issue_key=issue_key,
        incident_id=incident_id,
        ticket_id=ticket_id,
        title=title,
        status=status,
        severity=severity,
        affected_area=affected_area,
        affected_service=affected_service,
        owner_team=owner_team,
        reporter_email=reporter_email,
        source=source,
        environment=environment,
        summary=summary,
        latest_customer_message=latest_customer_message,
        latest_response=latest_response,
        tags_json=json.dumps(
            infer_issue_tags(
                affected_area=affected_area,
                severity=severity,
                owner_team=owner_team,
                environment=environment,
                source=source,
            )
        ),
        attributes_json=json.dumps(attributes),
        created_at=created_at,
        updated_at=created_at,
    )
    db.add(issue)
    db.flush()
    return issue


def get_support_issue_by_reference(db: Session, reference: str | None) -> SupportIssue | None:
    if not reference:
        return None

    normalized = reference.strip().upper()
    issue = db.get(SupportIssue, normalized)
    if issue is not None:
        return issue

    return (
        db.query(SupportIssue)
        .filter((SupportIssue.ticket_id == normalized) | (SupportIssue.incident_id == normalized))
        .one_or_none()
    )


def get_latest_support_issue_by_reporter(db: Session, reporter_email: str | None) -> SupportIssue | None:
    if not reporter_email:
        return None

    return (
        db.query(SupportIssue)
        .filter(SupportIssue.reporter_email == reporter_email.strip().lower())
        .order_by(SupportIssue.updated_at.desc())
        .first()
    )


def extract_issue_reference(message: str) -> str | None:
    match = ISSUE_REFERENCE_PATTERN.search(message)
    return match.group(0).upper() if match else None


def update_support_issue_status(
    db: Session,
    *,
    ticket_id: str,
    status: str,
    latest_response: str | None = None,
) -> SupportIssue | None:
    issue = db.query(SupportIssue).filter(SupportIssue.ticket_id == ticket_id).one_or_none()
    if issue is None:
        return None

    issue.status = status
    if latest_response:
        issue.latest_response = latest_response
    issue.updated_at = datetime.now(UTC)
    db.flush()
    return issue


def hydrate_issue_tags(issue: SupportIssue) -> list[str]:
    try:
        values = json.loads(issue.tags_json)
        return [str(value) for value in values if value]
    except json.JSONDecodeError:
        return []


def get_support_issue_by_ticket_id(db: Session, ticket_id: str) -> SupportIssue | None:
    return db.query(SupportIssue).filter(SupportIssue.ticket_id == ticket_id).one_or_none()


def get_support_issue_transcript(issue: SupportIssue) -> str:
    try:
        attributes = json.loads(issue.attributes_json)
    except json.JSONDecodeError:
        attributes = {}
    transcript = attributes.get("conversation_transcript")
    if isinstance(transcript, str) and transcript.strip():
        return transcript.strip()

    fallback_lines = [
        f"User: {issue.latest_customer_message.strip()}" if issue.latest_customer_message.strip() else "",
        f"ASC: {issue.latest_response.strip()}" if issue.latest_response.strip() else "",
    ]
    return "\n".join(line for line in fallback_lines if line)
