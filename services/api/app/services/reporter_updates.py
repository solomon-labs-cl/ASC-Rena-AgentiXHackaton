from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.models.audit import AuditEvent
from app.models.incident import Incident
from app.models.ticket import Ticket
from app.schemas.reporter import ReporterUpdateRecord


def list_reporter_updates(
    db: Session,
    *,
    incident_id: str | None = None,
    ticket_id: str | None = None,
    reporter_email: str | None = None,
    limit: int = 20,
) -> list[ReporterUpdateRecord]:
    query = (
        db.query(AuditEvent, Incident, Ticket)
        .join(Incident, Incident.id == AuditEvent.incident_id)
        .join(Ticket, Ticket.incident_id == Incident.id)
        .filter(AuditEvent.event_type == "reporter.notification_sent")
        .order_by(AuditEvent.created_at.desc())
    )

    if incident_id:
        query = query.filter(Incident.id == incident_id)
    if ticket_id:
        query = query.filter(Ticket.id == ticket_id)
    if reporter_email:
        query = query.filter(Incident.reporter_email == reporter_email.strip().lower())

    rows = query.limit(limit).all()
    records: list[ReporterUpdateRecord] = []

    for audit_row, incident, ticket in rows:
        try:
            payload = json.loads(audit_row.payload_json)
        except json.JSONDecodeError:
            payload = {}

        records.append(
            ReporterUpdateRecord(
                incident_id=incident.id,
                ticket_id=ticket.id,
                ticket_title=ticket.title,
                ticket_status=ticket.status,
                channel=str(payload.get("channel", "in_app")),
                recipient=str(payload.get("recipient")) if payload.get("recipient") else incident.reporter_email,
                subject=str(payload.get("subject", "Resolution update available")),
                message=str(payload.get("message", "Your incident was resolved.")),
                created_at=audit_row.created_at,
            )
        )

    return records
