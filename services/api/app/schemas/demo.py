from typing import Literal

from pydantic import BaseModel

from app.schemas.incident import IncidentResponse


class DemoScenarioRecord(BaseModel):
    scenario_id: str
    title: str
    tagline: str
    affected_area: str
    evidence_type: Literal["image", "log"]
    evidence_filename: str
    recommended: bool
    expected_owner_team: str
    expected_flow: str


class DemoSeedResponse(BaseModel):
    seeded_count: int
    incidents: list[IncidentResponse]
