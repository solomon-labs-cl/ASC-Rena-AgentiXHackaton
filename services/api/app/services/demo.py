from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Literal
from uuid import uuid4

from sqlalchemy.orm import Session

from app.models.audit import AuditEvent
from app.models.ticket import Ticket
from app.schemas.demo import DemoScenarioRecord, DemoSeedResponse
from app.schemas.incident import IncidentCreate, IncidentResponse
from app.services.runtime import persist_seeded_evidence, run_seed_triage
from app.services.tickets import update_ticket_status


@dataclass(frozen=True, slots=True)
class DemoScenario:
    scenario_id: str
    title: str
    tagline: str
    description: str
    affected_area: str
    evidence_type: Literal["image", "log"]
    evidence_filename: str
    reporter_email: str
    expected_owner_team: str
    expected_flow: str
    recommended: bool = False


DEMO_SCENARIOS: tuple[DemoScenario, ...] = (
    DemoScenario(
        scenario_id="checkout-failure-screenshot",
        title="Checkout failure with screenshot",
        tagline="Payment fails immediately after submit.",
        description="Checkout failed right after I clicked Pay now. The page says payment could not be completed and the cart is still there.",
        affected_area="Checkout",
        evidence_type="image",
        evidence_filename="checkout-failure.png",
        reporter_email="alex@luma.test",
        expected_owner_team="Checkout Ops",
        expected_flow="checkout failure with screenshot -> triage -> ticket -> dispatch -> resolution -> reporter update",
        recommended=True,
    ),
    DemoScenario(
        scenario_id="coupon-rejected-log",
        title="Coupon rejection from checkout log",
        tagline="A promotions issue routed from log evidence.",
        description="SPRING12 is being rejected during checkout even though the campaign should still be active.",
        affected_area="Promotions",
        evidence_type="log",
        evidence_filename="coupon-rejected.log",
        reporter_email="support@luma.test",
        expected_owner_team="Promotions Ops",
        expected_flow="coupon rejection log -> retrieval -> promotions routing -> ticket",
    ),
    DemoScenario(
        scenario_id="media-gallery-timeout",
        title="Product gallery timeout",
        tagline="A product detail page media failure shown through screenshot evidence.",
        description="The product gallery is failing to load on the Nova 27 page and customers only see an empty image frame.",
        affected_area="Media",
        evidence_type="image",
        evidence_filename="media-gallery.png",
        reporter_email="qa@luma.test",
        expected_owner_team="Commerce Platform",
        expected_flow="media screenshot -> evidence extraction -> storefront ticket",
    ),
    DemoScenario(
        scenario_id="duplicate-order-log",
        title="Duplicate order creation",
        tagline="Orders pipeline issue with idempotency hints in the logs.",
        description="Support reported two orders created for one payment attempt. The log points to duplicate creation in the orders pipeline.",
        affected_area="Orders",
        evidence_type="log",
        evidence_filename="order-duplicate.log",
        reporter_email="ops@luma.test",
        expected_owner_team="Orders Platform",
        expected_flow="orders log -> triage -> duplicate order ticket",
    ),
    DemoScenario(
        scenario_id="auth-session-lockout",
        title="Session lockout after sign-in",
        tagline="Authentication issue shown through a UI screenshot.",
        description="A customer signs in successfully and then gets blocked by a session verification error on the account screen.",
        affected_area="Auth",
        evidence_type="image",
        evidence_filename="auth-lockout.png",
        reporter_email="cx@luma.test",
        expected_owner_team="Identity",
        expected_flow="auth screenshot -> intake -> routing -> support response",
    ),
)


def list_demo_scenarios() -> list[DemoScenarioRecord]:
    return [
        DemoScenarioRecord(
            scenario_id=scenario.scenario_id,
            title=scenario.title,
            tagline=scenario.tagline,
            affected_area=scenario.affected_area,
            evidence_type=scenario.evidence_type,
            evidence_filename=scenario.evidence_filename,
            recommended=scenario.recommended,
            expected_owner_team=scenario.expected_owner_team,
            expected_flow=scenario.expected_flow,
        )
        for scenario in DEMO_SCENARIOS
    ]


def seed_all_demo_scenarios(db: Session) -> DemoSeedResponse:
    results = [run_demo_scenario(db, scenario.scenario_id) for scenario in DEMO_SCENARIOS]
    return DemoSeedResponse(seeded_count=len(results), incidents=results)


def run_demo_scenario(db: Session, scenario_id: str) -> IncidentResponse:
    scenario = next((candidate for candidate in DEMO_SCENARIOS if candidate.scenario_id == scenario_id), None)
    if scenario is None:
        raise ValueError("Unknown incident template.")

    payload = IncidentCreate(
        title=scenario.title,
        description=scenario.description,
        affected_service=(
            "checkout-api"
            if scenario.affected_area == "Checkout"
            else "promotions-engine"
            if scenario.affected_area == "Promotions"
            else "media-cdn"
            if scenario.affected_area == "Media"
            else "orders-service"
            if scenario.affected_area == "Orders"
            else "identity-service"
        ),
        affected_area=scenario.affected_area,
        reported_severity="High" if scenario.affected_area in {"Checkout", "Orders", "Auth"} else "Medium",
        source="Operations review",
        environment="Production",
        evidence_type=scenario.evidence_type,
        reporter_email=scenario.reporter_email,
    )
    incident_id = f"INC-{uuid4().hex[:8].upper()}"
    evidence_filename, stored_path, content_type, size_bytes, sha256, evidence_guardrail = persist_seeded_evidence(
        incident_id=incident_id,
        evidence_filename=scenario.evidence_filename,
        evidence_type=scenario.evidence_type,
    )
    response = run_seed_triage(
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
    db.add(
        AuditEvent(
            id=f"AUD-{uuid4().hex[:8].upper()}",
            incident_id=response.incident_id,
            event_type="demo.scenario_triggered",
            payload_json=json.dumps(
                {
                    "scenario_id": scenario.scenario_id,
                    "scenario_title": scenario.title,
                    "expected_flow": scenario.expected_flow,
                }
            ),
            created_at=response.created_at,
        )
    )
    db.commit()
    return response


def ensure_bootstrap_demo_ticket(db: Session) -> None:
    resolved_ticket_exists = db.query(Ticket).filter(Ticket.status == "Resolved").first()
    if resolved_ticket_exists is not None:
        has_reporter_update = (
            db.query(AuditEvent)
            .filter(
                AuditEvent.incident_id == resolved_ticket_exists.incident_id,
                AuditEvent.event_type == "reporter.notification_sent",
            )
            .first()
            is not None
        )
        if not has_reporter_update:
            update_ticket_status(
                db,
                resolved_ticket_exists.id,
                "Resolved",
                "Customer update backfilled for the completed lifecycle view.",
            )
        return

    response = run_demo_scenario(db, "media-gallery-timeout")
    updated_ticket = update_ticket_status(
        db,
        response.ticket_id,
        "Resolved",
        "Resolved during the morning triage sweep to keep a completed lifecycle example visible.",
    )
    if updated_ticket is None:
        return

    db.add(
        AuditEvent(
            id=f"AUD-{uuid4().hex[:8].upper()}",
            incident_id=response.incident_id,
            event_type="demo.bootstrap_seeded",
            payload_json=json.dumps(
                {
                    "ticket_id": response.ticket_id,
                    "scenario_id": "media-gallery-timeout",
                    "status": "Resolved",
                }
            ),
            created_at=response.created_at,
        )
    )
    db.commit()


def _demo_root() -> Path:
    primary_path = Path("/app/data/demo/evidence")
    repo_path = Path("/app") / "data" / "demo" / "evidence"
    local_path = Path("data/demo/evidence")

    if primary_path.exists():
        return primary_path
    if repo_path.exists():
        return repo_path
    return local_path


def demo_asset_path(filename: str) -> Path:
    path = _demo_root() / filename
    if not path.exists():
        raise FileNotFoundError(f"Evidence asset not found: {filename}")
    return path
