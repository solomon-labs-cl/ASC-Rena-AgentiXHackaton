# DECISIONS.md

## Purpose

Record technical and product decisions so the team does not drift back into ambiguity.

## Document Relationships

- `specs.md` defines the current product contract.
- `ARCHITECTURE.md` explains how these decisions are implemented.
- `CONTEXT.md` summarizes them.
- `PLAN.md` orders them in time.

## Decision Log

### D-001. `specs.md` Is the Source of Truth

Date: 2026-04-08

All scope, stack, and naming definitions are consolidated in `specs.md`.

### D-002. Python + FastAPI Backend

Date: 2026-04-08

Python 3.11+ with FastAPI is the main backend.

Reason:

- it matches the brief,
- it fits the required agent runtime cleanly,
- it simplifies the agent, RAG, and observability layers.

### D-003. Python Agent Runtime for Orchestration

Date: 2026-04-08

The main orchestration runtime lives in the Python backend.

### D-004. OpenAI API Client in the Backend

Date: 2026-04-08

The backend uses an OpenAI API client for multimodal reasoning and embeddings.

### D-005. Single Runtime with Conceptual Agents

Date: 2026-04-08

There is one runtime with a conceptual separation between intake, routing, context, triage, ticketing, and response.

### D-006. MVP Multimodality

Date: 2026-04-08

The MVP supports:

- text + screenshot
- text + log

Audio and video remain out of scope.

### D-007. Single E-commerce Vertical

Date: 2026-04-08

The fake store is `Luma Home`, focused on premium home goods and living essentials.

### D-008. YAML as the Main Human-Editable Format

Date: 2026-04-08

Agents, bootstrap rules, and operational catalogs must be readable and versionable in YAML.

### D-009. Qdrant as the Only Vector Store

Date: 2026-04-08

No second vector store or knowledge graph will be added in the MVP.

### D-010. Integrated Fake Ticketing

Date: 2026-04-08

The fake ticketing experience lives inside the main frontend. A separate app will not be created unless it materially improves the demo.

### D-011. Governance Surface Is Mandatory

Date: 2026-04-08

The governance surface is part of the MVP. The visible UI focuses on support context uploads, assistant behavior controls, active rules visibility, ownership mapping visibility, and recent executions. Lower-level rule evaluation still lives in the runtime even if governance is intentionally lightweight.

### D-012. Observability Must Be Visible in the Demo

Date: 2026-04-08

The demo must show useful logs, traces, or metrics. It is not enough for them to exist somewhere hidden.

### D-013. Main Demo Scenario

Date: 2026-04-08

The main demo scenario is a checkout failure with a screenshot, routed to `Checkout Ops`.

### D-014. Docker Compose Is the Submission Path

Date: 2026-04-09

The evaluator path is:

- copy `.env.example` to `.env`
- set `OPENAI_API_KEY`
- run `docker compose up --build`

The repository must keep that path credible without hidden manual steps.
