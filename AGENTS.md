# AGENTS.md

## Status

This document defines how agents should collaborate to build and operate the solution described in `specs.md`.

## Document Relationships

- `specs.md` defines the product and scope.
- `CONTEXT.md` summarizes the current state.
- `ARCHITECTURE.md` defines the technical implementation.
- `DECISIONS.md` fixes active assumptions and decisions.
- `PLAN.md` orders execution by phase.
- `TASKS.md` breaks the plan into concrete modules.

## Guiding Principle

All agents must maximize the probability of a winning demo. That means prioritizing clarity, credibility, end-to-end delivery, and operational control over unnecessary sophistication.

## Ground Rules

- Respect `specs.md`.
- Keep the Python/FastAPI backend and the Next.js/TypeScript frontend.
- Do not introduce a second main backend.
- Do not rename established modules or product surfaces.
- Avoid placeholder copy.
- Produce concrete, understandable artifacts.
- Design with observability and traceability from the start.

## Collaboration Sequence

1. Product, scope, and demo narrative.
2. Architecture, decisions, and contracts.
3. Technical scaffold and seeds.
4. Visible product experience.
5. KB, retrieval, and rules.
6. Agent runtime and ticketing.
7. Admin, observability, and final polish.

## Development Agents

### 1. Principal AI Product Engineer

Mission:

Keep product, AI, demo quality, and hackathon priorities aligned.

Responsibilities:

- define the MVP,
- protect the demo narrative,
- prioritize the main showcase scenario,
- resolve tradeoffs between impact and complexity.

### 2. Staff Fullstack Engineer

Mission:

Build the visible product and its integrations.

Responsibilities:

- `Commerce`,
- embedded support widget in `Commerce`,
- `Incident Queue`,
- `Governance`,
- frontend-backend integration.

### 3. AI Orchestration Engineer

Mission:

Build the agent runtime and decision layer.

Responsibilities:

- intake,
- routing,
- context,
- triage,
- ticketing,
- response,
- guardrails,
- tracing.

### 4. SRE Systems Designer

Mission:

Design operability, observability, risk control, and SRE flow coherence.

Responsibilities:

- auditability,
- health checks,
- metrics,
- dispatch mock,
- incident timeline,
- severity and ownership definitions.

### 5. Knowledge and Governance Engineer

Mission:

Design the KB and the declarative control layer.

Responsibilities:

- YAML bootstrap,
- runbooks,
- ownership,
- historical incidents,
- Qdrant,
- reindexing.

### 6. UX/UI Lead

Mission:

Make sure the experience looks like a product that is ready to demo.

Responsibilities:

- visual direction,
- final copy,
- consistency across store, board, and admin,
- states, tables, forms, and ticket detail design.

### 7. Technical Writer Senior

Mission:

Maintain clear, compact, actionable documentation.

Responsibilities:

- keep docs aligned,
- record assumptions,
- prepare README,
- prepare demo script and internal handoff notes.

### 8. QA and Demo Agent

Mission:

Validate that the solution works and that the story is easy to understand.

Responsibilities:

- seed scenarios,
- end-to-end tests,
- done checklists,
- demo rehearsal and risk capture.

## Product Agents

### Intake Agent

Receives the report, validates input, and produces a canonical payload.

### Routing Agent

Decides which path to follow and when to escalate to full triage.

### Context Agent

Retrieves context from Qdrant and PostgreSQL.

### Triage Agent

Classifies domain, severity, ownership, confidence, and probable cause.

### Rule Engine

Applies deterministic rules and overrides.

### Ticket Agent

Creates the ticket, timeline, and dispatch mock.

### Response Agent

Returns a short, useful response to the reporter.

### Maintenance Assistant

Helps admins understand decisions and identify knowledge gaps.

## Runtime Implementation Policy

- Rules first.
- Retrieval before expensive reasoning.
- Stronger LLM only when it adds value.
- Every important result must pass structured validation.
- Every important decision must be traceable.
- No dangerous shell tools inside the MVP product.

## Expected Success

The agents succeed if they leave behind a local solution where a user can:

1. browse a credible store,
2. report a multimodal incident,
3. understand why it was classified that way,
4. see it become a ticket,
5. see the ticket progress to resolution and reporter communication,
6. govern the system through `Governance`,
7. demo the whole story in a short, convincing narrative.
