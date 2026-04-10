import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.audit import AuditEvent
from app.models.incident import Incident
from app.models.ticket import Ticket
from app.schemas.admin import (
    AdminIncidentRecord,
    ExecutionRecord,
    KnowledgeOverview,
    KnowledgeSourceRecord,
    OwnershipRecord,
    RuleRecord,
    RuleUpdate,
)
from app.schemas.governance import (
    SupportAssistantProfileRecord,
    SupportAssistantProfileUpdate,
    SupportContextDocumentRecord,
    SupportPresetRecord,
)
from app.services.knowledge import get_knowledge_overview
from app.services.rules import load_all_rules, load_bootstrap_rules, save_all_rules
from app.services.support_config import (
    get_resolved_support_prompt,
    list_support_context_documents,
    save_support_profile,
    upload_support_context_document,
)


def _ownership_path() -> Path:
    primary_path = Path("/app/knowledge/seed/ownership/teams.yaml")
    local_path = Path("knowledge/seed/ownership/teams.yaml")
    return primary_path if primary_path.exists() else local_path


def _summarize_audit_payload(payload_json: str) -> str:
    try:
        payload = json.loads(payload_json)
    except json.JSONDecodeError:
        return "Execution event recorded."

    for key in (
        "scenario_title",
        "normalized_summary",
        "evidence_summary",
        "subject",
        "message",
        "severity",
        "backend",
        "next_status",
        "owner_team",
        "ticket_id",
    ):
        if payload.get(key):
            return str(payload[key])
    return "Execution event recorded."


def list_rule_records() -> list[RuleRecord]:
    records: list[RuleRecord] = []
    for rule in load_all_rules():
        records.append(
            RuleRecord(
                rule_id=str(rule.get("id")),
                kind=str(rule.get("kind")),
                enabled=bool(rule.get("enabled", False)),
                priority=int(rule.get("priority", 0)),
                when=dict(rule.get("when", {})),
                then=dict(rule.get("then", {})),
            )
        )
    return records


def update_rule_record(rule_id: str, payload: RuleUpdate) -> RuleRecord | None:
    rules = load_all_rules()
    updated_rule: dict[str, object] | None = None

    for rule in rules:
        if str(rule.get("id")) != rule_id:
            continue
        rule["enabled"] = payload.enabled
        rule["priority"] = payload.priority
        rule["when"] = payload.when
        rule["then"] = payload.then
        updated_rule = rule
        break

    if updated_rule is None:
        return None

    save_all_rules(rules)
    return RuleRecord(
        rule_id=str(updated_rule.get("id")),
        kind=str(updated_rule.get("kind")),
        enabled=bool(updated_rule.get("enabled", False)),
        priority=int(updated_rule.get("priority", 0)),
        when=dict(updated_rule.get("when", {})),
        then=dict(updated_rule.get("then", {})),
    )


def list_admin_incidents(db: Session) -> list[AdminIncidentRecord]:
    rows = (
        db.query(Incident, Ticket)
        .join(Ticket, Ticket.incident_id == Incident.id)
        .order_by(Incident.created_at.desc())
        .all()
    )
    return [
        AdminIncidentRecord(
            incident_id=incident.id,
            ticket_id=ticket.id,
            affected_area=incident.affected_area,
            status=ticket.status,
            severity=ticket.severity,
            owner_team=ticket.owner_team,
            confidence=ticket.confidence,
            created_at=incident.created_at,
        )
        for incident, ticket in rows
    ]


def list_ownership_records() -> list[OwnershipRecord]:
    import yaml

    ownership_path = _ownership_path()
    if not ownership_path.exists():
        return []

    document = yaml.safe_load(ownership_path.read_text(encoding="utf-8")) or {}
    return [
        OwnershipRecord(
            team_name=str(team.get("name", "")),
            domains=[str(domain) for domain in team.get("domains", []) if str(domain)],
        )
        for team in document.get("teams", [])
        if team.get("name")
    ]


def list_execution_records(db: Session, limit: int = 20) -> list[ExecutionRecord]:
    incident_ticket_map = {
        incident_id: ticket_id
        for incident_id, ticket_id in db.query(Ticket.incident_id, Ticket.id).all()
    }
    rows = db.query(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(limit).all()
    return [
        ExecutionRecord(
            incident_id=row.incident_id,
            ticket_id=incident_ticket_map.get(row.incident_id),
            event_type=row.event_type,
            summary=_summarize_audit_payload(row.payload_json),
            created_at=row.created_at,
        )
        for row in rows
    ]


def get_admin_knowledge_overview(db: Session, force_refresh: bool = False) -> KnowledgeOverview:
    state = get_knowledge_overview(db, force_refresh=force_refresh)
    return KnowledgeOverview(
        collection_name=state.collection_name,
        backend=state.backend,
        status=state.status,
        total_documents=state.total_documents,
        total_chunks=state.total_chunks,
        last_indexed_at=state.last_indexed_at,
        last_error=state.last_error,
        sources=[
            KnowledgeSourceRecord(
                source_id=source.source_id,
                title=source.title,
                source_type=source.source_type,
                domain=source.domain,
                owner_team=source.owner_team,
                snippet=source.content[:180],
                path=source.path,
            )
            for source in state.sources[:6]
        ],
    )


def get_support_assistant_profile() -> SupportAssistantProfileRecord:
    profile, presets, resolved_system_prompt = get_resolved_support_prompt()
    return SupportAssistantProfileRecord(
        active_preset_id=profile.active_preset_id,
        tone=profile.tone,
        response_length=profile.response_length,
        extra_instructions=profile.extra_instructions,
        base_system_prompt_override=profile.base_system_prompt_override,
        resolved_system_prompt=resolved_system_prompt,
        presets=[
            SupportPresetRecord(
                preset_id=preset.preset_id,
                name=preset.name,
                description=preset.description,
                base_system_prompt=preset.base_system_prompt,
            )
            for preset in presets
        ],
    )


def update_support_assistant_profile(payload: SupportAssistantProfileUpdate) -> SupportAssistantProfileRecord:
    save_support_profile(
        active_preset_id=payload.active_preset_id,
        tone=payload.tone,
        response_length=payload.response_length,
        extra_instructions=payload.extra_instructions,
        base_system_prompt_override=payload.base_system_prompt_override,
    )
    return get_support_assistant_profile()


def list_support_context_records() -> list[SupportContextDocumentRecord]:
    return [
        SupportContextDocumentRecord(
            document_id=document.document_id,
            title=document.title,
            file_name=document.file_name,
            file_type=document.file_type,
            size_bytes=document.size_bytes,
            uploaded_at=document.uploaded_at,
            snippet=document.snippet,
            tags=document.tags,
        )
        for document in list_support_context_documents()
    ]


def create_support_context_record(file) -> SupportContextDocumentRecord:
    document = upload_support_context_document(file)
    return SupportContextDocumentRecord(
        document_id=document.document_id,
        title=document.title,
        file_name=document.file_name,
        file_type=document.file_type,
        size_bytes=document.size_bytes,
        uploaded_at=document.uploaded_at,
        snippet=document.snippet,
        tags=document.tags,
    )
