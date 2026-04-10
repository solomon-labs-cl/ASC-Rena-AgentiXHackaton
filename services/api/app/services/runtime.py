from __future__ import annotations

import json
from datetime import UTC, datetime
from time import perf_counter
from uuid import uuid4

from fastapi import UploadFile
from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode
from sqlalchemy.orm import Session

from app.agents.evidence import maybe_extract_evidence
from app.agents.intake import maybe_run_intake_agent
from app.agents.observability_summary import maybe_generate_issue_summary
from app.agents.triage import maybe_run_triage_agent
from app.models.audit import AuditEvent
from app.models.incident import Incident, IncidentAttachment
from app.models.ticket import Ticket, TicketEvent
from app.schemas.audit import AuditEventRecord
from app.schemas.incident import IncidentCreate, IncidentDetail, IncidentResponse
from app.services.files import persist_attachment, persist_attachment_bytes, sha256_hex, validate_attachment
from app.services.guardrails import (
    sanitize_evidence_contents,
    sanitize_reporter_payload,
    validate_evidence_output,
    validate_intake_output,
    validate_triage_output,
)
from app.services.knowledge import retrieve_context
from app.services.observability import fallback_issue_summary, upsert_incident_observability_run
from app.services.rules import evaluate_rules

tracer = trace.get_tracer(__name__)


def _elapsed_ms(started_at: float) -> int:
    return max(1, int((perf_counter() - started_at) * 1000))


def persist_evidence(
    incident_id: str,
    evidence_file: UploadFile,
    evidence_type: str,
) -> tuple[str, str, str, int, str, dict[str, object]]:
    contents = validate_attachment(evidence_file, evidence_type)
    sanitized_contents, file_assessment = sanitize_evidence_contents(contents, evidence_type)
    _, stored_path = persist_attachment(incident_id, evidence_file, sanitized_contents)
    return (
        evidence_file.filename or "evidence",
        stored_path,
        evidence_file.content_type or "application/octet-stream",
        len(sanitized_contents),
        sha256_hex(sanitized_contents),
        {
            "modified": file_assessment.modified,
            "redaction_labels": file_assessment.redaction_labels,
            "suspicious_patterns": file_assessment.suspicious_patterns,
            "prompt_injection_suspected": file_assessment.prompt_injection_suspected,
            "preview": file_assessment.preview,
        },
    )


def persist_seeded_evidence(
    incident_id: str,
    evidence_filename: str,
    evidence_type: str,
) -> tuple[str, str, str, int, str, dict[str, object]]:
    from app.services.demo import demo_asset_path

    asset_path = demo_asset_path(evidence_filename)
    contents = asset_path.read_bytes()
    sanitized_contents, file_assessment = sanitize_evidence_contents(contents, evidence_type)
    _, stored_path = persist_attachment_bytes(incident_id, evidence_filename, sanitized_contents)
    content_type = "image/png" if evidence_type == "image" else "text/plain"
    return (
        evidence_filename,
        stored_path,
        content_type,
        len(sanitized_contents),
        sha256_hex(sanitized_contents),
        {
            "modified": file_assessment.modified,
            "redaction_labels": file_assessment.redaction_labels,
            "suspicious_patterns": file_assessment.suspicious_patterns,
            "prompt_injection_suspected": file_assessment.prompt_injection_suspected,
            "preview": file_assessment.preview,
        },
    )


def create_incident_record(
    db: Session,
    incident_id: str,
    payload: IncidentCreate,
    evidence_filename: str,
    stored_path: str,
    content_type: str,
    size_bytes: int,
    sha256: str,
) -> tuple[Incident, IncidentAttachment]:
    created_at = datetime.now(UTC)
    incident = Incident(
        id=incident_id,
        description=payload.description,
        affected_area=payload.affected_area or "Catalog",
        evidence_type=payload.evidence_type,
        reporter_email=payload.reporter_email,
        created_at=created_at,
    )
    db.add(incident)
    # Persist the incident row first so dependent bootstrap events cannot race FK checks.
    db.flush()

    attachment = IncidentAttachment(
        id=f"ATT-{uuid4().hex[:8].upper()}",
        incident_id=incident.id,
        original_filename=evidence_filename,
        stored_path=stored_path,
        content_type=content_type,
        size_bytes=size_bytes,
        sha256=sha256,
        created_at=created_at,
    )
    db.add(attachment)
    db.add(
        AuditEvent(
            id=f"AUD-{uuid4().hex[:8].upper()}",
            incident_id=incident.id,
            event_type="incident.received",
            payload_json=json.dumps(
                {
                    "affected_area": incident.affected_area,
                    "title": payload.title,
                    "affected_service": payload.affected_service,
                    "reported_severity": payload.reported_severity,
                    "source": payload.source,
                    "environment": payload.environment,
                    "notes": payload.notes,
                    "evidence_type": incident.evidence_type,
                    "evidence_filename": evidence_filename,
                }
            ),
            created_at=created_at,
        )
    )
    db.flush()
    return incident, attachment


def run_seed_triage(
    db: Session,
    incident_id: str,
    payload: IncidentCreate,
    evidence_filename: str,
    stored_path: str,
    content_type: str,
    size_bytes: int,
    sha256: str,
    evidence_guardrail: dict[str, object],
) -> IncidentResponse:
    total_started_at = perf_counter()
    stage_timings: dict[str, int] = {}

    with tracer.start_as_current_span("incident.run_seed_triage") as root_span:
        trace_id = f"{root_span.get_span_context().trace_id:032x}"
        if trace_id == "0" * 32:
            trace_id = uuid4().hex
        root_span.set_attribute("agentx.incident_id", incident_id)
        root_span.set_attribute("agentx.evidence_type", payload.evidence_type)

        try:
            with tracer.start_as_current_span("incident.guardrails_input") as span:
                started_at = perf_counter()
                sanitized_payload, input_guardrail = sanitize_reporter_payload(payload)
                prompt_injection_suspected = input_guardrail.prompt_injection_suspected or bool(
                    evidence_guardrail.get("prompt_injection_suspected", False)
                )
                stage_timings["guardrails_input"] = _elapsed_ms(started_at)
                span.set_attribute("agentx.prompt_injection_suspected", prompt_injection_suspected)
                span.set_attribute("agentx.redaction_count", len(input_guardrail.redaction_labels) + len(evidence_guardrail.get("redaction_labels", [])))

            started_at = perf_counter()
            incident, _attachment = create_incident_record(
                db=db,
                incident_id=incident_id,
                payload=sanitized_payload,
                evidence_filename=evidence_filename,
                stored_path=stored_path,
                content_type=content_type,
                size_bytes=size_bytes,
                sha256=sha256,
            )
            stage_timings["persist_received"] = _elapsed_ms(started_at)

            ticket_id = f"OPS-{uuid4().hex[:6].upper()}"
            created_at = incident.created_at
            db.add(
                AuditEvent(
                    id=f"AUD-{uuid4().hex[:8].upper()}",
                    incident_id=incident.id,
                    event_type="guardrails.input_evaluated",
                    payload_json=json.dumps(
                        {
                            "description_modified": input_guardrail.modified,
                            "description_redactions": input_guardrail.redaction_labels,
                            "description_suspicious_patterns": input_guardrail.suspicious_patterns,
                            "evidence_modified": evidence_guardrail.get("modified", False),
                            "evidence_redactions": evidence_guardrail.get("redaction_labels", []),
                            "evidence_suspicious_patterns": evidence_guardrail.get("suspicious_patterns", []),
                            "prompt_injection_suspected": prompt_injection_suspected,
                        }
                    ),
                    created_at=created_at,
                )
            )

            with tracer.start_as_current_span("incident.evidence_extraction") as span:
                started_at = perf_counter()
                evidence_run = maybe_extract_evidence(
                    payload=sanitized_payload,
                    evidence_path=stored_path,
                    evidence_filename=evidence_filename,
                    content_type=content_type,
                )
                evidence_extraction, evidence_validation = validate_evidence_output(
                    evidence_run.output,
                    sanitized_payload.affected_area or "Catalog",
                )
                stage_timings["evidence_extraction"] = _elapsed_ms(started_at)
                span.set_attribute("agentx.used_llm", evidence_run.used_llm)
                span.set_attribute("agentx.total_tokens", evidence_run.usage.total_tokens if evidence_run.usage else 0)

            with tracer.start_as_current_span("incident.intake") as span:
                started_at = perf_counter()
                intake_run = maybe_run_intake_agent(
                    payload=sanitized_payload,
                    evidence_path=stored_path,
                    evidence_filename=evidence_filename,
                    content_type=content_type,
                )
                intake_decision, intake_validation = validate_intake_output(
                    intake_run.output,
                    sanitized_payload.description,
                    evidence_extraction.suggested_domain if evidence_extraction else (sanitized_payload.affected_area or "Catalog"),
                )
                stage_timings["intake"] = _elapsed_ms(started_at)
                span.set_attribute("agentx.used_llm", intake_run.used_llm)
                span.set_attribute("agentx.total_tokens", intake_run.usage.total_tokens if intake_run.usage else 0)

            effective_area = (
                evidence_extraction.suggested_domain
                if evidence_extraction and evidence_extraction.suggested_domain in {"Checkout", "Cart", "Catalog", "Auth", "Orders", "Promotions", "Media"}
                else (
                    intake_decision.suspected_domain
                    if intake_decision and intake_decision.suspected_domain in {"Checkout", "Cart", "Catalog", "Auth", "Orders", "Promotions", "Media"}
                    else incident.affected_area
                )
            )
            if effective_area != incident.affected_area:
                incident.affected_area = effective_area

            if evidence_extraction:
                db.add(
                    AuditEvent(
                        id=f"AUD-{uuid4().hex[:8].upper()}",
                        incident_id=incident.id,
                        event_type="evidence.extracted",
                        payload_json=json.dumps(
                            {
                                "evidence_summary": evidence_extraction.evidence_summary,
                                "extracted_signals": evidence_extraction.extracted_signals,
                                "visible_error_text": evidence_extraction.visible_error_text,
                                "likely_user_action": evidence_extraction.likely_user_action,
                                "suggested_domain": evidence_extraction.suggested_domain,
                                "prompt_injection_suspected": evidence_extraction.prompt_injection_suspected or prompt_injection_suspected,
                                "confidence": evidence_extraction.confidence,
                            }
                        ),
                        created_at=created_at,
                    )
                )

            if intake_decision:
                db.add(
                    AuditEvent(
                        id=f"AUD-{uuid4().hex[:8].upper()}",
                        incident_id=incident.id,
                        event_type="intake.normalized",
                        payload_json=json.dumps(
                            {
                                "normalized_summary": intake_decision.normalized_summary,
                                "normalized_description": intake_decision.normalized_description,
                                "suspected_domain": intake_decision.suspected_domain,
                                "severity_hint": intake_decision.severity_hint,
                                "customer_impact": intake_decision.customer_impact,
                                "evidence_summary": intake_decision.evidence_summary,
                                "needs_more_context": intake_decision.needs_more_context,
                                "suspicious_instructions": intake_decision.suspicious_instructions or prompt_injection_suspected,
                            }
                        ),
                        created_at=created_at,
                    )
                )

            with tracer.start_as_current_span("incident.rules") as span:
                started_at = perf_counter()
                overrides, applied_rules = evaluate_rules(
                    description=(
                        f"{sanitized_payload.title or ''} "
                        f"{intake_decision.normalized_description if intake_decision else sanitized_payload.description} "
                        f"{sanitized_payload.notes or ''}"
                    ).strip(),
                    affected_area=effective_area,
                    has_evidence=True,
                )
                stage_timings["rules"] = _elapsed_ms(started_at)
                span.set_attribute("agentx.applied_rules", len(applied_rules))

            with tracer.start_as_current_span("incident.retrieval") as span:
                started_at = perf_counter()
                retrieval_backend, retrieval_hits = retrieve_context(
                    db=db,
                    query=(
                        f"{sanitized_payload.title or ''} "
                        f"{sanitized_payload.affected_service or ''} "
                        f"{sanitized_payload.environment or ''} "
                        f"{effective_area} "
                        f"{intake_decision.normalized_description if intake_decision else sanitized_payload.description} "
                        f"{sanitized_payload.notes or ''} "
                        f"{evidence_extraction.evidence_summary if evidence_extraction else ''} "
                        f"{intake_decision.evidence_summary if intake_decision else ''}"
                    ),
                    domain=effective_area,
                    limit=5,
                )
                stage_timings["retrieval"] = _elapsed_ms(started_at)
                span.set_attribute("agentx.retrieval_backend", retrieval_backend)
                span.set_attribute("agentx.retrieval_hits", len(retrieval_hits))

            runbook_hits = [hit for hit in retrieval_hits if hit.source_type == "runbook"]
            incident_hits = [hit for hit in retrieval_hits if hit.source_type == "incident"]
            ownership_hits = [hit for hit in retrieval_hits if hit.source_type == "ownership"]
            context_sources = list(dict.fromkeys(hit.title for hit in retrieval_hits[:4]))
            similar_incidents = list(dict.fromkeys(hit.title for hit in incident_hits[:2]))

            severity = overrides.get(
                "severity",
                sanitized_payload.reported_severity
                or (intake_decision.severity_hint if intake_decision else ("High" if effective_area == "Checkout" else "Medium")),
            )
            inferred_owner_team = (
                ownership_hits[0].owner_team
                if ownership_hits and ownership_hits[0].owner_team
                else (runbook_hits[0].owner_team if runbook_hits and runbook_hits[0].owner_team else None)
            )
            owner_team = overrides.get(
                "owner_team",
                inferred_owner_team or ("Checkout Ops" if effective_area == "Checkout" else "Commerce Platform"),
            )
            summary = (
                intake_decision.normalized_summary
                if intake_decision
                else (
                    "Checkout failure reported with supporting evidence."
                    if effective_area == "Checkout"
                    else "Customer-facing storefront issue reported with supporting evidence."
                )
            )
            probable_cause_base = (
                "Checkout flow is failing after payment submission."
                if effective_area == "Checkout"
                else "A storefront regression is affecting a customer-facing flow."
            )
            probable_cause = (
                f"{probable_cause_base} Similar context matched {incident_hits[0].title.lower()}."
                if incident_hits
                else probable_cause_base
            )
            if evidence_extraction and evidence_extraction.visible_error_text:
                probable_cause = f"{probable_cause} Evidence points to: {evidence_extraction.visible_error_text[0]}."
            suggested_next_step = (
                "Check recent deployment changes and payment gateway health."
                if effective_area == "Checkout"
                else "Inspect the affected page and verify the latest frontend deployment."
            )
            suggested_runbook = runbook_hits[0].title if runbook_hits else (
                "Checkout Failure Runbook"
                if effective_area == "Checkout"
                else "Commerce Incident Triage Runbook"
            )
            dispatch_status = f"Sent to {owner_team}"
            evidence_summary = (
                evidence_extraction.evidence_summary
                if evidence_extraction
                else (intake_decision.evidence_summary if intake_decision else "Evidence uploaded with the report.")
            )
            extracted_signals = evidence_extraction.extracted_signals if evidence_extraction else []
            prompt_injection_suspected = prompt_injection_suspected or bool(evidence_extraction and evidence_extraction.prompt_injection_suspected)
            title = sanitized_payload.title or (
                "Checkout fails after Pay now"
                if effective_area == "Checkout"
                else "Customer-facing incident requires triage"
            )

            with tracer.start_as_current_span("incident.triage") as span:
                started_at = perf_counter()
                triage_run = maybe_run_triage_agent(sanitized_payload, intake_decision, evidence_extraction, retrieval_hits, applied_rules)
                agent_decision, triage_validation = validate_triage_output(
                    triage_run.output,
                    fallback_severity=severity,
                    fallback_owner_team=owner_team,
                    fallback_summary=summary,
                    fallback_probable_cause=probable_cause,
                    fallback_next_step=suggested_next_step,
                    fallback_runbook=suggested_runbook,
                )
                stage_timings["triage"] = _elapsed_ms(started_at)
                span.set_attribute("agentx.used_llm", triage_run.used_llm)
                span.set_attribute("agentx.total_tokens", triage_run.usage.total_tokens if triage_run.usage else 0)

            if agent_decision:
                severity = agent_decision.severity
                owner_team = agent_decision.owner_team
                summary = agent_decision.summary
                probable_cause = agent_decision.probable_cause
                suggested_next_step = agent_decision.suggested_next_step
                suggested_runbook = agent_decision.suggested_runbook
                dispatch_status = f"Sent to {owner_team}"
                confidence = agent_decision.confidence
            else:
                confidence = 0.88 if runbook_hits else 0.82 if effective_area == "Checkout" else 0.67

            with tracer.start_as_current_span("incident.persist_result") as span:
                started_at = perf_counter()
                ticket = Ticket(
                    id=ticket_id,
                    incident_id=incident.id,
                    title=title,
                    status="Triaged",
                    severity=severity,
                    domain=effective_area,
                    owner_team=owner_team,
                    confidence=confidence,
                    summary=summary,
                    probable_cause=probable_cause,
                    suggested_next_step=suggested_next_step,
                    suggested_runbook=suggested_runbook,
                    dispatch_status=dispatch_status,
                    created_at=created_at,
                )
                db.add(ticket)
                db.add_all(
                    [
                        TicketEvent(
                            id=f"TEV-{uuid4().hex[:8].upper()}",
                            ticket_id=ticket.id,
                            type="reported",
                            message="Incident received from reporter.",
                            created_at=created_at,
                        ),
                        TicketEvent(
                            id=f"TEV-{uuid4().hex[:8].upper()}",
                            ticket_id=ticket.id,
                            type="triaged",
                            message=summary,
                            created_at=created_at,
                        ),
                        TicketEvent(
                            id=f"TEV-{uuid4().hex[:8].upper()}",
                            ticket_id=ticket.id,
                            type="dispatched",
                            message=dispatch_status,
                            created_at=created_at,
                        ),
                    ]
                )
                db.add(
                    AuditEvent(
                        id=f"AUD-{uuid4().hex[:8].upper()}",
                        incident_id=incident.id,
                        event_type="context.retrieved",
                        payload_json=json.dumps(
                            {
                                "backend": retrieval_backend,
                                "hits": [
                                    {
                                        "title": hit.title,
                                        "source_type": hit.source_type,
                                        "score": round(hit.score, 4),
                                    }
                                    for hit in retrieval_hits
                                ],
                            }
                        ),
                        created_at=created_at,
                    )
                )
                db.add(
                    AuditEvent(
                        id=f"AUD-{uuid4().hex[:8].upper()}",
                        incident_id=incident.id,
                        event_type="guardrails.output_validated",
                        payload_json=json.dumps(
                            {
                                "evidence_issues": evidence_validation.issues,
                                "evidence_corrected_fields": evidence_validation.corrected_fields,
                                "intake_issues": intake_validation.issues,
                                "intake_corrected_fields": intake_validation.corrected_fields,
                                "triage_issues": triage_validation.issues,
                                "triage_corrected_fields": triage_validation.corrected_fields,
                                "agent_errors": {
                                    "evidence": evidence_run.error,
                                    "intake": intake_run.error,
                                    "triage": triage_run.error,
                                },
                            }
                        ),
                        created_at=created_at,
                    )
                )
                db.add(
                    AuditEvent(
                        id=f"AUD-{uuid4().hex[:8].upper()}",
                        incident_id=incident.id,
                        event_type="triage.completed",
                        payload_json=json.dumps(
                            {
                                "ticket_id": ticket.id,
                                "severity": severity,
                                "owner_team": owner_team,
                                "confidence": confidence,
                                "effective_area": effective_area,
                                "title": title,
                                "affected_service": sanitized_payload.affected_service,
                                "reported_severity": sanitized_payload.reported_severity,
                                "source": sanitized_payload.source,
                                "environment": sanitized_payload.environment,
                                "notes": sanitized_payload.notes,
                                "evidence_summary": evidence_summary,
                                "extracted_signals": extracted_signals,
                                "prompt_injection_suspected": prompt_injection_suspected,
                                "context_sources": context_sources,
                                "similar_incidents": similar_incidents,
                                "applied_rules": applied_rules,
                                "used_evidence_llm": evidence_run.used_llm,
                                "used_intake_llm": intake_run.used_llm,
                                "used_llm": triage_run.used_llm,
                                "guardrails_triggered": bool(
                                    input_guardrail.modified
                                    or evidence_guardrail.get("modified", False)
                                    or evidence_validation.had_corrections
                                    or intake_validation.had_corrections
                                    or triage_validation.had_corrections
                                    or prompt_injection_suspected
                                ),
                            }
                        ),
                        created_at=created_at,
                    )
                )

                llm_usage = [
                    {"stage": "evidence_extraction", **evidence_run.usage.to_dict(), **(evidence_run.meta.to_dict() if evidence_run.meta else {})}
                    for _ in [0]
                    if evidence_run.usage is not None
                ] + [
                    {"stage": "intake", **intake_run.usage.to_dict(), **(intake_run.meta.to_dict() if intake_run.meta else {})}
                    for _ in [0]
                    if intake_run.usage is not None
                ] + [
                    {"stage": "triage", **triage_run.usage.to_dict(), **(triage_run.meta.to_dict() if triage_run.meta else {})}
                    for _ in [0]
                    if triage_run.usage is not None
                ]
                observability_summary_run = maybe_generate_issue_summary(
                    title=title,
                    summary=summary,
                    probable_cause=probable_cause,
                    owner_team=owner_team,
                    severity=severity,
                )
                issue_summary = (
                    observability_summary_run.output.summary
                    if observability_summary_run.output is not None and observability_summary_run.output.summary.strip()
                    else fallback_issue_summary(title=title, summary=summary, owner_team=owner_team)
                )
                if observability_summary_run.usage is not None:
                    llm_usage.append(
                        {
                            "stage": "observability_summary",
                            **observability_summary_run.usage.to_dict(),
                            **(observability_summary_run.meta.to_dict() if observability_summary_run.meta else {}),
                        }
                    )
                total_input_tokens = sum(int(entry.get("input_tokens", 0)) for entry in llm_usage)
                total_output_tokens = sum(int(entry.get("output_tokens", 0)) for entry in llm_usage)
                total_tokens = sum(int(entry.get("total_tokens", 0)) for entry in llm_usage)
                total_requests = sum(int(entry.get("requests", 0)) for entry in llm_usage)
                stage_timings["persist_result"] = _elapsed_ms(started_at)
                stage_timings["total"] = _elapsed_ms(total_started_at)

                upsert_incident_observability_run(
                    db,
                    incident_id=incident.id,
                    ticket_id=ticket.id,
                    ticket_title=title,
                    issue_summary=issue_summary,
                    trace_id=trace_id,
                    status="triaged",
                    retrieval_backend=retrieval_backend,
                    retrieval_hits=len(retrieval_hits),
                    llm_requests=total_requests,
                    input_tokens=total_input_tokens,
                    output_tokens=total_output_tokens,
                    total_tokens=total_tokens,
                    total_duration_ms=stage_timings["total"],
                    stage_timings=stage_timings,
                    llm_usage=llm_usage,
                    created_at=created_at,
                )
                span.set_attribute("agentx.ticket_id", ticket.id)
                span.set_attribute("agentx.total_tokens", total_tokens)

            db.commit()
            root_span.set_status(Status(StatusCode.OK))
            root_span.set_attribute("agentx.ticket_id", ticket.id)
            root_span.set_attribute("agentx.retrieval_backend", retrieval_backend)
            root_span.set_attribute("agentx.retrieval_hits", len(retrieval_hits))
            root_span.set_attribute("agentx.total_duration_ms", stage_timings["total"])

            return IncidentResponse(
                incident_id=incident.id,
                ticket_id=ticket.id,
                title=title,
                status="triaged",
                severity=severity,
                owner_team=owner_team,
                confidence=confidence,
                summary=summary,
                probable_cause=probable_cause,
                suggested_next_step=suggested_next_step,
                suggested_runbook=suggested_runbook,
                dispatch_status=dispatch_status,
                evidence_summary=evidence_summary,
                extracted_signals=extracted_signals,
                prompt_injection_suspected=prompt_injection_suspected,
                context_sources=context_sources,
                similar_incidents=similar_incidents,
                applied_rules=applied_rules,
                created_at=created_at,
            )
        except Exception as exc:
            root_span.record_exception(exc)
            root_span.set_status(Status(StatusCode.ERROR, str(exc)))
            raise


def get_incident_detail(db: Session, incident_id: str) -> IncidentDetail | None:
    incident = db.get(Incident, incident_id)
    if incident is None or not incident.attachments:
        return None

    attachment = incident.attachments[0]
    received_audit = (
        db.query(AuditEvent)
        .filter(AuditEvent.incident_id == incident.id, AuditEvent.event_type == "incident.received")
        .order_by(AuditEvent.created_at.desc())
        .first()
    )
    received_payload = json.loads(received_audit.payload_json) if received_audit else {}
    return IncidentDetail(
        incident_id=incident.id,
        title=received_payload.get("title"),
        description=incident.description,
        affected_service=received_payload.get("affected_service"),
        affected_area=incident.affected_area,
        reported_severity=received_payload.get("reported_severity"),
        source=received_payload.get("source"),
        environment=received_payload.get("environment"),
        notes=received_payload.get("notes"),
        evidence_type=incident.evidence_type,
        reporter_email=incident.reporter_email,
        evidence_filename=attachment.original_filename,
        evidence_path=attachment.stored_path,
        created_at=incident.created_at,
    )


def list_incident_audit_events(db: Session, incident_id: str) -> list[AuditEventRecord]:
    rows = (
        db.query(AuditEvent)
        .filter(AuditEvent.incident_id == incident_id)
        .order_by(AuditEvent.created_at.asc())
        .all()
    )
    return [
        AuditEventRecord(event_type=row.event_type, payload_json=row.payload_json, created_at=row.created_at)
        for row in rows
    ]
