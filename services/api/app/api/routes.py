import json

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import PlainTextResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, generate_latest
from sqlalchemy.orm import Session
from uuid import uuid4

from app.core.db import get_db
from app.schemas.admin import AdminIncidentRecord, ExecutionRecord, KnowledgeOverview, OwnershipRecord, RuleRecord, RuleUpdate
from app.schemas.audit import AuditEventRecord
from app.schemas.demo import DemoScenarioRecord, DemoSeedResponse
from app.schemas.governance import SupportAssistantProfileRecord, SupportAssistantProfileUpdate, SupportContextDocumentRecord
from app.schemas.incident import IncidentCreate, IncidentDetail, IncidentResponse
from app.schemas.observability import ObservabilityRunRecord, ObservabilitySummary
from app.schemas.reporter import ReporterUpdateRecord
from app.schemas.support import SupportChatResponse
from app.schemas.support import SupportConversationTurn
from app.schemas.ticket import TicketCommunicationCreate, TicketNoteCreate, TicketRecord, TicketStatusUpdate
from app.services.observability import get_observability_summary, list_recent_observability_runs
from app.services.reporter_updates import list_reporter_updates
from app.services.support_issues import get_support_issue_by_ticket_id, get_support_issue_transcript
from app.services.support_chat import handle_support_chat
from app.services.demo import list_demo_scenarios, run_demo_scenario, seed_all_demo_scenarios
from app.services.admin import (
    get_admin_knowledge_overview,
    get_support_assistant_profile,
    list_admin_incidents,
    list_execution_records,
    list_ownership_records,
    list_rule_records,
    list_support_context_records,
    create_support_context_record,
    update_rule_record,
    update_support_assistant_profile,
)
from app.services.runtime import get_incident_detail, list_incident_audit_events, persist_evidence, run_seed_triage
from app.services.tickets import add_ticket_note, get_ticket_record, list_ticket_records_filtered, send_ticket_communication, update_ticket_status

router = APIRouter()
incident_counter = Counter("incident_intake_total", "Total incidents received")


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/metrics")
def metrics() -> PlainTextResponse:
    return PlainTextResponse(generate_latest().decode("utf-8"), media_type=CONTENT_TYPE_LATEST)


@router.post("/api/incidents", response_model=IncidentResponse, status_code=status.HTTP_201_CREATED)
def create_incident(
    title: str | None = Form(default=None),
    description: str = Form(...),
    affected_service: str | None = Form(default=None),
    affected_area: str = Form(...),
    reported_severity: str | None = Form(default=None),
    source: str | None = Form(default=None),
    environment: str | None = Form(default=None),
    notes: str | None = Form(default=None),
    evidence_type: str = Form(...),
    reporter_email: str | None = Form(default=None),
    evidence_file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> IncidentResponse:
    incident_counter.inc()
    payload = IncidentCreate(
        title=title,
        description=description,
        affected_service=affected_service,
        affected_area=affected_area,
        reported_severity=reported_severity,
        source=source,
        environment=environment,
        notes=notes,
        evidence_type=evidence_type,
        reporter_email=reporter_email,
    )
    incident_id = f"INC-{uuid4().hex[:8].upper()}"
    evidence_filename, stored_path, content_type, size_bytes, sha256, evidence_guardrail = persist_evidence(
        incident_id=incident_id,
        evidence_file=evidence_file,
        evidence_type=evidence_type,
    )
    return run_seed_triage(
        db=db,
        incident_id=incident_id,
        payload=payload,
        evidence_filename=evidence_filename,
        stored_path=stored_path,
        content_type=content_type,
        size_bytes=size_bytes,
        sha256=sha256,
        evidence_guardrail=evidence_guardrail,
    )


@router.post("/api/support/chat", response_model=SupportChatResponse)
def support_chat(
    message: str = Form(...),
    shortcut: str | None = Form(default=None),
    reporter_email: str | None = Form(default=None),
    issue_reference: str | None = Form(default=None),
    evidence_type: str | None = Form(default=None),
    evidence_file: UploadFile | None = File(default=None),
    history_json: str | None = Form(default=None),
    db: Session = Depends(get_db),
) -> SupportChatResponse:
    history: list[SupportConversationTurn] = []
    if history_json:
        try:
            parsed_history = json.loads(history_json)
            history = [SupportConversationTurn.model_validate(item) for item in parsed_history]
        except (json.JSONDecodeError, ValueError, TypeError) as exc:
            raise HTTPException(status_code=422, detail="Invalid support conversation history.") from exc

    return handle_support_chat(
        db=db,
        message=message,
        shortcut=shortcut,
        reporter_email=reporter_email,
        issue_reference=issue_reference,
        evidence_type=evidence_type,
        evidence_file=evidence_file,
        history=history,
    )


@router.get("/api/tickets", response_model=list[TicketRecord])
def tickets(
    status: str | None = None,
    severity: str | None = None,
    owner_team: str | None = None,
    domain: str | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
) -> list[TicketRecord]:
    return list_ticket_records_filtered(
        db,
        status=status,
        severity=severity,
        owner_team=owner_team,
        domain=domain,
        search=search,
    )


@router.get("/api/tickets/{ticket_id}", response_model=TicketRecord)
def ticket_detail(ticket_id: str, db: Session = Depends(get_db)) -> TicketRecord:
    ticket = get_ticket_record(db, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@router.get("/api/tickets/{ticket_id}/conversation.txt")
def ticket_conversation_transcript(ticket_id: str, db: Session = Depends(get_db)) -> Response:
    issue = get_support_issue_by_ticket_id(db, ticket_id)
    if issue is not None:
        transcript = get_support_issue_transcript(issue)
        filename = f"{issue.issue_key.lower()}-conversation.txt"
    else:
        ticket = get_ticket_record(db, ticket_id)
        if ticket is None:
            raise HTTPException(status_code=404, detail="Support conversation not found")
        transcript = "\n".join(
            line
            for line in [
                f"User: {ticket.reporter_notes}" if ticket.reporter_notes else "",
                f"User: {ticket.summary}" if not ticket.reporter_notes else "",
                f"ASC: Ticket {ticket.ticket_id} was created and routed to {ticket.owner_team}.",
                f"ASC: Suggested next step: {ticket.suggested_next_step}",
            ]
            if line
        )
        filename = f"{ticket.ticket_id.lower()}-conversation.txt"
    return Response(
        content=transcript,
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.patch("/api/tickets/{ticket_id}/status", response_model=TicketRecord)
def ticket_status_update(
    ticket_id: str,
    payload: TicketStatusUpdate,
    db: Session = Depends(get_db),
) -> TicketRecord:
    ticket = update_ticket_status(db, ticket_id, payload.status, payload.note)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@router.post("/api/tickets/{ticket_id}/notes", response_model=TicketRecord)
def ticket_add_note(
    ticket_id: str,
    payload: TicketNoteCreate,
    db: Session = Depends(get_db),
) -> TicketRecord:
    ticket = add_ticket_note(db, ticket_id, payload)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@router.post("/api/tickets/{ticket_id}/communications", response_model=TicketRecord)
def ticket_send_communication(
    ticket_id: str,
    payload: TicketCommunicationCreate,
    db: Session = Depends(get_db),
) -> TicketRecord:
    try:
        ticket = send_ticket_communication(db, ticket_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@router.get("/api/incidents/{incident_id}", response_model=IncidentDetail)
def incident_detail(incident_id: str, db: Session = Depends(get_db)) -> IncidentDetail:
    incident = get_incident_detail(db, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident


@router.get("/api/incidents/{incident_id}/audit", response_model=list[AuditEventRecord])
def incident_audit(incident_id: str, db: Session = Depends(get_db)) -> list[AuditEventRecord]:
    return list_incident_audit_events(db, incident_id)


@router.get("/api/reporter-updates", response_model=list[ReporterUpdateRecord])
def reporter_updates(
    incident_id: str | None = None,
    ticket_id: str | None = None,
    reporter_email: str | None = None,
    limit: int = 20,
    db: Session = Depends(get_db),
) -> list[ReporterUpdateRecord]:
    return list_reporter_updates(
        db,
        incident_id=incident_id,
        ticket_id=ticket_id,
        reporter_email=reporter_email,
        limit=limit,
    )


@router.get("/api/observability/summary", response_model=ObservabilitySummary)
def observability_summary(db: Session = Depends(get_db)) -> ObservabilitySummary:
    return get_observability_summary(db)


@router.get("/api/observability/runs", response_model=list[ObservabilityRunRecord])
def observability_runs(limit: int = 20, db: Session = Depends(get_db)) -> list[ObservabilityRunRecord]:
    return list_recent_observability_runs(db, limit=limit)


@router.get("/api/demo/scenarios", response_model=list[DemoScenarioRecord])
def demo_scenarios() -> list[DemoScenarioRecord]:
    return list_demo_scenarios()


@router.post("/api/demo/scenarios/{scenario_id}/run", response_model=IncidentResponse)
def demo_run_scenario(scenario_id: str, db: Session = Depends(get_db)) -> IncidentResponse:
    try:
        return run_demo_scenario(db, scenario_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/api/demo/seed", response_model=DemoSeedResponse)
def demo_seed(db: Session = Depends(get_db)) -> DemoSeedResponse:
    try:
        return seed_all_demo_scenarios(db)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/api/admin/rules", response_model=list[RuleRecord])
def admin_rules() -> list[RuleRecord]:
    return list_rule_records()


@router.patch("/api/admin/rules/{rule_id}", response_model=RuleRecord)
def admin_rule_update(rule_id: str, payload: RuleUpdate) -> RuleRecord:
    rule = update_rule_record(rule_id, payload)
    if rule is None:
        raise HTTPException(status_code=404, detail="Rule not found")
    return rule


@router.get("/api/admin/incidents", response_model=list[AdminIncidentRecord])
def admin_incidents(db: Session = Depends(get_db)) -> list[AdminIncidentRecord]:
    return list_admin_incidents(db)


@router.get("/api/admin/ownership", response_model=list[OwnershipRecord])
def admin_ownership() -> list[OwnershipRecord]:
    return list_ownership_records()


@router.get("/api/admin/executions", response_model=list[ExecutionRecord])
def admin_executions(limit: int = 20, db: Session = Depends(get_db)) -> list[ExecutionRecord]:
    return list_execution_records(db, limit=limit)


@router.get("/api/admin/knowledge", response_model=KnowledgeOverview)
def admin_knowledge(db: Session = Depends(get_db)) -> KnowledgeOverview:
    return get_admin_knowledge_overview(db)


@router.post("/api/admin/knowledge/reindex", response_model=KnowledgeOverview)
def admin_knowledge_reindex(db: Session = Depends(get_db)) -> KnowledgeOverview:
    return get_admin_knowledge_overview(db, force_refresh=True)


@router.get("/api/admin/support-profile", response_model=SupportAssistantProfileRecord)
def admin_support_profile() -> SupportAssistantProfileRecord:
    return get_support_assistant_profile()


@router.patch("/api/admin/support-profile", response_model=SupportAssistantProfileRecord)
def admin_support_profile_update(payload: SupportAssistantProfileUpdate) -> SupportAssistantProfileRecord:
    return update_support_assistant_profile(payload)


@router.get("/api/admin/support-context", response_model=list[SupportContextDocumentRecord])
def admin_support_context() -> list[SupportContextDocumentRecord]:
    return list_support_context_records()


@router.post("/api/admin/support-context", response_model=SupportContextDocumentRecord, status_code=status.HTTP_201_CREATED)
def admin_support_context_upload(file: UploadFile = File(...)) -> SupportContextDocumentRecord:
    try:
        return create_support_context_record(file)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
