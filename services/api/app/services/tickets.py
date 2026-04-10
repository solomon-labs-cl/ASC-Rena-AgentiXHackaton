import json
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy.orm import Session, joinedload

from app.models.audit import AuditEvent
from app.models.incident import Incident
from app.models.ticket import Ticket, TicketEvent
from app.schemas.ticket import DispatchRecord, GuardrailSummary, StructuredProcessingSummary
from app.schemas.ticket import ReporterUpdate as ReporterUpdateRecord
from app.schemas.ticket import TicketCommunicationCreate, TicketEvent as TicketEventRecord
from app.schemas.ticket import TicketNoteCreate, TicketRecord
from app.services.support_issues import update_support_issue_status


def _read_triage_metadata(
    audit_events: list[AuditEvent],
) -> tuple[
    list[str],
    list[str],
    list[str],
    str,
    list[str],
    bool,
    list[ReporterUpdateRecord],
    dict[str, str | None],
    GuardrailSummary,
    StructuredProcessingSummary,
]:
    evidence_summary = ""
    extracted_signals: list[str] = []
    prompt_injection_suspected = False
    reporter_updates: list[ReporterUpdateRecord] = []
    guardrail_summary = GuardrailSummary(
        suspicious_input=False,
        redaction_labels=[],
        suspicious_patterns=[],
        input_modified=False,
        evidence_modified=False,
        output_validated=False,
        corrected_fields=[],
    )
    structured_processing = StructuredProcessingSummary(
        normalized_intake_generated=False,
        evidence_extraction_validated=False,
        schema_validation_passed=False,
        triage_decision_persisted=False,
        validation_notes=[],
    )
    incident_metadata: dict[str, str | None] = {
        "affected_service": None,
        "environment": None,
        "source": None,
        "reported_severity": None,
        "notes": None,
    }
    for audit_event in sorted(audit_events, key=lambda item: item.created_at, reverse=True):
        if audit_event.event_type == "incident.received":
            payload = json.loads(audit_event.payload_json)
            incident_metadata = {
                "affected_service": str(payload.get("affected_service")) if payload.get("affected_service") else None,
                "environment": str(payload.get("environment")) if payload.get("environment") else None,
                "source": str(payload.get("source")) if payload.get("source") else None,
                "reported_severity": str(payload.get("reported_severity")) if payload.get("reported_severity") else None,
                "notes": str(payload.get("notes")) if payload.get("notes") else None,
            }
        if audit_event.event_type == "reporter.notification_sent":
            payload = json.loads(audit_event.payload_json)
            reporter_updates.append(
                ReporterUpdateRecord(
                    channel=str(payload.get("channel", "in_app")),
                    recipient=str(payload.get("recipient")) if payload.get("recipient") else None,
                    subject=str(payload.get("subject", "Resolution update available")),
                    message=str(payload.get("message", "Your issue was resolved.")),
                    created_at=audit_event.created_at,
                )
            )
        if audit_event.event_type == "guardrails.input_evaluated":
            payload = json.loads(audit_event.payload_json)
            redaction_labels = [
                *[str(value) for value in payload.get("description_redactions", [])],
                *[str(value) for value in payload.get("evidence_redactions", [])],
            ]
            suspicious_patterns = [
                *[str(value) for value in payload.get("description_suspicious_patterns", [])],
                *[str(value) for value in payload.get("evidence_suspicious_patterns", [])],
            ]
            guardrail_summary = guardrail_summary.model_copy(
                update={
                    "suspicious_input": bool(payload.get("prompt_injection_suspected", False)),
                    "redaction_labels": list(dict.fromkeys(redaction_labels)),
                    "suspicious_patterns": list(dict.fromkeys(suspicious_patterns)),
                    "input_modified": bool(payload.get("description_modified", False)),
                    "evidence_modified": bool(payload.get("evidence_modified", False)),
                }
            )
        if audit_event.event_type == "guardrails.output_validated":
            payload = json.loads(audit_event.payload_json)
            corrected_fields = [
                *[str(value) for value in payload.get("evidence_corrected_fields", [])],
                *[str(value) for value in payload.get("intake_corrected_fields", [])],
                *[str(value) for value in payload.get("triage_corrected_fields", [])],
            ]
            issues = [
                *[str(value) for value in payload.get("evidence_issues", [])],
                *[str(value) for value in payload.get("intake_issues", [])],
                *[str(value) for value in payload.get("triage_issues", [])],
            ]
            guardrail_summary = guardrail_summary.model_copy(
                update={
                    "output_validated": True,
                    "corrected_fields": list(dict.fromkeys([*corrected_fields, *issues])),
                }
            )
            structured_processing = structured_processing.model_copy(
                update={
                    "schema_validation_passed": True,
                    "validation_notes": list(
                        dict.fromkeys(
                            [
                                *structured_processing.validation_notes,
                                "Structured output validated",
                                *[
                                    f"Adjusted {field.replace('_', ' ')}"
                                    for field in corrected_fields[:4]
                                ],
                            ]
                        )
                    ),
                }
            )
        if audit_event.event_type == "intake.normalized":
            structured_processing = structured_processing.model_copy(
                update={
                    "normalized_intake_generated": True,
                    "validation_notes": list(
                        dict.fromkeys([*structured_processing.validation_notes, "Normalized intake generated"])
                    ),
                }
            )
        if audit_event.event_type == "evidence.extracted":
            structured_processing = structured_processing.model_copy(
                update={
                    "evidence_extraction_validated": True,
                    "validation_notes": list(
                        dict.fromkeys([*structured_processing.validation_notes, "Evidence extraction validated"])
                    ),
                }
            )
        if audit_event.event_type != "evidence.extracted":
            continue
        payload = json.loads(audit_event.payload_json)
        evidence_summary = str(payload.get("evidence_summary", ""))
        extracted_signals = [str(value) for value in payload.get("extracted_signals", [])]
        prompt_injection_suspected = bool(payload.get("prompt_injection_suspected", False))
        break

    for audit_event in sorted(audit_events, key=lambda item: item.created_at, reverse=True):
        if audit_event.event_type != "triage.completed":
            continue
        payload = json.loads(audit_event.payload_json)
        return (
            [str(value) for value in payload.get("context_sources", [])],
            [str(value) for value in payload.get("similar_incidents", [])],
            [str(value) for value in payload.get("applied_rules", [])],
            evidence_summary or str(payload.get("evidence_summary", "")),
            extracted_signals or [str(value) for value in payload.get("extracted_signals", [])],
            prompt_injection_suspected or bool(payload.get("prompt_injection_suspected", False)),
            list(reversed(reporter_updates)),
            incident_metadata,
            guardrail_summary,
            structured_processing.model_copy(
                update={
                    "triage_decision_persisted": True,
                    "validation_notes": list(
                        dict.fromkeys([*structured_processing.validation_notes, "Triage decision persisted"])
                    ),
                }
            ),
        )
    return [], [], [], evidence_summary, extracted_signals, prompt_injection_suspected, list(reversed(reporter_updates)), incident_metadata, guardrail_summary, structured_processing


def _to_ticket_record(ticket: Ticket, audit_events: list[AuditEvent]) -> TicketRecord:
    incident = ticket.incident
    attachment = incident.attachments[0]
    context_sources, similar_incidents, applied_rules, evidence_summary, extracted_signals, prompt_injection_suspected, reporter_updates, incident_metadata, guardrail_summary, structured_processing = _read_triage_metadata(
        audit_events
    )
    dispatch_event = next((event for event in sorted(ticket.events, key=lambda item: item.created_at, reverse=True) if event.type == "dispatched"), None)
    return TicketRecord(
        ticket_id=ticket.id,
        incident_id=ticket.incident_id,
        title=ticket.title,
        status=ticket.status,
        severity=ticket.severity,
        domain=ticket.domain,
        affected_service=incident_metadata["affected_service"],
        environment=incident_metadata["environment"],
        source=incident_metadata["source"],
        reported_severity=incident_metadata["reported_severity"],
        reporter_notes=incident_metadata["notes"],
        owner_team=ticket.owner_team,
        confidence=ticket.confidence,
        summary=ticket.summary,
        probable_cause=ticket.probable_cause,
        suggested_next_step=ticket.suggested_next_step,
        suggested_runbook=ticket.suggested_runbook,
        dispatch_status=ticket.dispatch_status,
        evidence_summary=evidence_summary,
        extracted_signals=extracted_signals,
        prompt_injection_suspected=prompt_injection_suspected,
        guardrails=guardrail_summary,
        structured_processing=structured_processing,
        context_sources=context_sources,
        similar_incidents=similar_incidents,
        applied_rules=applied_rules,
        dispatch=DispatchRecord(
            destination_team=ticket.owner_team,
            channel="Queue routing",
            status=ticket.dispatch_status,
            created_at=dispatch_event.created_at if dispatch_event else None,
            preview=dispatch_event.message if dispatch_event else ticket.suggested_next_step,
        ),
        evidence_type=incident.evidence_type,
        evidence_filename=attachment.original_filename,
        reporter_email=incident.reporter_email,
        reporter_updates=reporter_updates,
        created_at=ticket.created_at,
        events=[
            TicketEventRecord(type=event.type, message=event.message, created_at=event.created_at)
            for event in sorted(ticket.events, key=lambda item: item.created_at)
        ],
    )


def list_ticket_records(db: Session) -> list[TicketRecord]:
    tickets = _build_ticket_query(db).all()
    incident_ids = [ticket.incident_id for ticket in tickets]
    audit_rows = (
        db.query(AuditEvent)
        .filter(AuditEvent.incident_id.in_(incident_ids))
        .order_by(AuditEvent.created_at.desc())
        .all()
        if incident_ids
        else []
    )
    audits_by_incident: dict[str, list[AuditEvent]] = {}
    for audit_row in audit_rows:
        audits_by_incident.setdefault(audit_row.incident_id, []).append(audit_row)
    return [_to_ticket_record(ticket, audits_by_incident.get(ticket.incident_id, [])) for ticket in tickets]


def _build_ticket_query(db: Session):
    return (
        db.query(Ticket)
        .options(joinedload(Ticket.events), joinedload(Ticket.incident).joinedload(Incident.attachments))
        .order_by(Ticket.created_at.desc())
    )


def list_ticket_records_filtered(
    db: Session,
    *,
    status: str | None = None,
    severity: str | None = None,
    owner_team: str | None = None,
    domain: str | None = None,
    search: str | None = None,
) -> list[TicketRecord]:
    query = _build_ticket_query(db)
    if status:
        query = query.filter(Ticket.status == status)
    if severity:
        query = query.filter(Ticket.severity == severity)
    if owner_team:
        query = query.filter(Ticket.owner_team == owner_team)
    if domain:
        query = query.filter(Ticket.domain == domain)
    if search:
        normalized = f"%{search.strip()}%"
        query = query.filter(Ticket.title.ilike(normalized) | Ticket.summary.ilike(normalized))

    tickets = query.all()
    incident_ids = [ticket.incident_id for ticket in tickets]
    audit_rows = (
        db.query(AuditEvent)
        .filter(AuditEvent.incident_id.in_(incident_ids))
        .order_by(AuditEvent.created_at.desc())
        .all()
        if incident_ids
        else []
    )
    audits_by_incident: dict[str, list[AuditEvent]] = {}
    for audit_row in audit_rows:
        audits_by_incident.setdefault(audit_row.incident_id, []).append(audit_row)
    return [_to_ticket_record(ticket, audits_by_incident.get(ticket.incident_id, [])) for ticket in tickets]


def get_ticket_record(db: Session, ticket_id: str) -> TicketRecord | None:
    ticket = (
        db.query(Ticket)
        .options(joinedload(Ticket.events), joinedload(Ticket.incident).joinedload(Incident.attachments))
        .filter(Ticket.id == ticket_id)
        .one_or_none()
    )
    if ticket is None:
        return None
    audit_events = (
        db.query(AuditEvent)
        .filter(AuditEvent.incident_id == ticket.incident_id)
        .order_by(AuditEvent.created_at.desc())
        .all()
    )
    return _to_ticket_record(ticket, audit_events)


def update_ticket_status(
    db: Session,
    ticket_id: str,
    next_status: str,
    note: str | None = None,
) -> TicketRecord | None:
    ticket = (
        db.query(Ticket)
        .options(joinedload(Ticket.events), joinedload(Ticket.incident).joinedload(Incident.attachments))
        .filter(Ticket.id == ticket_id)
        .one_or_none()
    )
    if ticket is None:
        return None

    previous_status = ticket.status
    ticket.status = next_status

    event_type = "status_changed"
    if next_status == "Resolved":
        event_type = "resolved"
    elif previous_status == "Resolved" and next_status != "Resolved":
        event_type = "reopened"

    message = (
        f"Status changed from {previous_status} to {next_status}."
        if previous_status != next_status
        else f"Status confirmed as {next_status}."
    )
    if note:
        message = f"{message} {note}"

    created_at = datetime.now(UTC)
    reporter_update_message: str | None = None
    reporter_subject: str | None = None
    reporter_channel: str | None = None

    if next_status == "Resolved":
        reporter_subject = "Your issue was resolved"
        reporter_update_message = (
            "The issue you reported has been resolved. "
            f"The team closed {ticket.title.lower()} and will keep monitoring the flow."
        )
        reporter_channel = "email" if ticket.incident.reporter_email else "in_app"

    db.add(
        TicketEvent(
            id=f"TEV-{uuid4().hex[:8].upper()}",
            ticket_id=ticket.id,
            type=event_type,
            message=message,
            created_at=created_at,
        )
    )
    if reporter_update_message:
        db.add(
            TicketEvent(
                id=f"TEV-{uuid4().hex[:8].upper()}",
                ticket_id=ticket.id,
                type="reporter_notified",
                message=reporter_update_message,
                created_at=created_at,
            )
        )
        update_support_issue_status(
            db,
            ticket_id=ticket.id,
            status=next_status,
            latest_response=reporter_update_message,
        )
    else:
        update_support_issue_status(
            db,
            ticket_id=ticket.id,
            status=next_status,
        )
    db.add(
        AuditEvent(
            id=f"AUD-{uuid4().hex[:8].upper()}",
            incident_id=ticket.incident_id,
            event_type="ticket.status_updated",
            payload_json=json.dumps(
                {
                    "ticket_id": ticket.id,
                    "previous_status": previous_status,
                    "next_status": next_status,
                    "note": note or "",
                }
            ),
            created_at=created_at,
        )
    )
    if reporter_update_message:
        db.add(
            AuditEvent(
                id=f"AUD-{uuid4().hex[:8].upper()}",
                incident_id=ticket.incident_id,
                event_type="reporter.notification_sent",
                payload_json=json.dumps(
                    {
                        "ticket_id": ticket.id,
                        "channel": reporter_channel,
                        "recipient": ticket.incident.reporter_email,
                        "subject": reporter_subject,
                        "message": reporter_update_message,
                        "status": next_status,
                    }
                ),
                created_at=created_at,
            )
        )
    db.add(ticket)
    db.commit()

    audit_events = (
        db.query(AuditEvent)
        .filter(AuditEvent.incident_id == ticket.incident_id)
        .order_by(AuditEvent.created_at.desc())
        .all()
    )
    db.refresh(ticket)
    return _to_ticket_record(ticket, audit_events)


def add_ticket_note(db: Session, ticket_id: str, payload: TicketNoteCreate) -> TicketRecord | None:
    ticket = (
        db.query(Ticket)
        .options(joinedload(Ticket.events), joinedload(Ticket.incident).joinedload(Incident.attachments))
        .filter(Ticket.id == ticket_id)
        .one_or_none()
    )
    if ticket is None:
        return None

    created_at = datetime.now(UTC)
    note_text = payload.note.strip()

    db.add(
        TicketEvent(
            id=f"TEV-{uuid4().hex[:8].upper()}",
            ticket_id=ticket.id,
            type="note_added",
            message=note_text,
            created_at=created_at,
        )
    )
    db.add(
        AuditEvent(
            id=f"AUD-{uuid4().hex[:8].upper()}",
            incident_id=ticket.incident_id,
            event_type="ticket.note_added",
            payload_json=json.dumps(
                {
                    "ticket_id": ticket.id,
                    "note": note_text,
                }
            ),
            created_at=created_at,
        )
    )
    db.commit()

    audit_events = (
        db.query(AuditEvent)
        .filter(AuditEvent.incident_id == ticket.incident_id)
        .order_by(AuditEvent.created_at.desc())
        .all()
    )
    db.refresh(ticket)
    return _to_ticket_record(ticket, audit_events)


def send_ticket_communication(db: Session, ticket_id: str, payload: TicketCommunicationCreate) -> TicketRecord | None:
    ticket = (
        db.query(Ticket)
        .options(joinedload(Ticket.events), joinedload(Ticket.incident).joinedload(Incident.attachments))
        .filter(Ticket.id == ticket_id)
        .one_or_none()
    )
    if ticket is None:
        return None

    created_at = datetime.now(UTC)
    message = payload.message.strip()
    subject = (payload.subject or "").strip()

    if payload.channel == "email":
        recipient = (payload.recipient or ticket.incident.reporter_email or "").strip()
        if not recipient:
            raise ValueError("Reporter email is required for email communication.")

        summary_message = subject or "Status update sent to the customer."
        db.add(
            TicketEvent(
                id=f"TEV-{uuid4().hex[:8].upper()}",
                ticket_id=ticket.id,
                type="customer_emailed",
                message=f"{summary_message} Recipient: {recipient}.",
                created_at=created_at,
            )
        )
        db.add(
            AuditEvent(
                id=f"AUD-{uuid4().hex[:8].upper()}",
                incident_id=ticket.incident_id,
                event_type="reporter.notification_sent",
                payload_json=json.dumps(
                    {
                        "ticket_id": ticket.id,
                        "channel": "email",
                        "recipient": recipient,
                        "subject": subject or "Status update available",
                        "message": message,
                        "status": ticket.status,
                    }
                ),
                created_at=created_at,
            )
        )
        update_support_issue_status(
            db,
            ticket_id=ticket.id,
            status=ticket.status,
            latest_response=message,
        )
    else:
        recipient = (payload.recipient or "Product Team").strip()
        db.add(
            TicketEvent(
                id=f"TEV-{uuid4().hex[:8].upper()}",
                ticket_id=ticket.id,
                type="team_notified",
                message=f"Slack sent to {recipient}.",
                created_at=created_at,
            )
        )
        db.add(
            AuditEvent(
                id=f"AUD-{uuid4().hex[:8].upper()}",
                incident_id=ticket.incident_id,
                event_type="team.notification_sent",
                payload_json=json.dumps(
                    {
                        "ticket_id": ticket.id,
                        "channel": "slack",
                        "recipient": recipient,
                        "subject": subject or "Product team update",
                        "message": message,
                        "status": ticket.status,
                    }
                ),
                created_at=created_at,
            )
        )

    db.commit()

    audit_events = (
        db.query(AuditEvent)
        .filter(AuditEvent.incident_id == ticket.incident_id)
        .order_by(AuditEvent.created_at.desc())
        .all()
    )
    db.refresh(ticket)
    return _to_ticket_record(ticket, audit_events)
