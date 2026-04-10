from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.services.demo import ensure_bootstrap_demo_ticket
from app.services.knowledge import sync_knowledge_index


@dataclass(slots=True)
class BootstrapReport:
    schema_initialized: bool = True
    knowledge_synced: bool = True
    lifecycle_seed_checked: bool = True


def run_startup_bootstrap(session: Session) -> BootstrapReport:
    """
    Keep first-run bootstrap explicit and localized.

    The API intentionally performs a small amount of deterministic setup at startup:
    - sync seeded knowledge into the retrieval layer
    - ensure one resolved lifecycle example exists when the queue is empty
    """

    sync_knowledge_index(session)
    ensure_bootstrap_demo_ticket(session)
    return BootstrapReport()
