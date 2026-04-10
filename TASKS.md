# TASKS.md

## Purpose

Break the work down by module with concrete acceptance criteria.

## Document Relationships

- `specs.md` defines scope.
- `PLAN.md` defines order.
- `ARCHITECTURE.md` defines implementation boundaries.

## Module 1. Foundation

### T1. Base Documentation

Acceptance:

- `specs.md`, `AGENTS.md`, `CONTEXT.md`, `ARCHITECTURE.md`, `DECISIONS.md`, `PLAN.md`, and `TASKS.md` are aligned.

### T2. Initial README

Acceptance:

- explains the goal, stack, quickstart, and demo narrative.

### T3. Repository Scaffold

Acceptance:

- frontend, backend, config, knowledge, and infra folders exist.

## Module 2. Commerce

### T4. Home and Catalog

Acceptance:

- realistic product grid,
- clean copy,
- visible categories,
- support entry is discoverable from the commerce flow.

### T5. Catalog Cards and Cart Rail

Acceptance:

- product cards stay visually consistent,
- cart is functional at a basic level,
- CTAs are clear.

### T6. Checkout and Support Handoff

Acceptance:

- checkout is navigable,
- support can be opened from the commerce flow,
- the commerce context makes the incident believable.

## Module 3. Embedded Support and Ticketing

### T7. Support Widget

Acceptance:

- is chat-first,
- accepts text,
- accepts screenshot or log,
- asks for missing details before creating an issue,
- returns a tracking number once the issue is created.

### T8. Incident Queue

Acceptance:

- Kanban board with `Triaged`, `In Progress`, and `Resolved`,
- minimum filters,
- centered ticket detail modal,
- evidence transcript download,
- detail view with evidence, owner, severity, reporter communication, notes, dispatch, and activity.

### T9. Dispatch Mock

Acceptance:

- there is a visible technical notification record with team, channel, status, and timestamp.

### T9b. Resolution Flow

Acceptance:

- a ticket can move through status progression,
- resolution creates a visible timeline entry,
- reopening remains possible when needed.

### T9c. Reporter Communication

Acceptance:

- resolving a ticket creates a visible customer-facing update,
- the update is visible in-product or through a visible mock channel,
- the reporter update can be traced back to the resolved ticket.

## Module 4. Backend Core

### T10. FastAPI Skeleton

Acceptance:

- `/health`,
- `/metrics`,
- base router.

### T11. Incident and Ticket Persistence

Acceptance:

- incidents and tickets persist,
- attachments have metadata,
- basic timeline exists.

### T12. Audit Log

Acceptance:

- every incident stores structured events.

## Module 5. KB and Retrieval

### T13. Knowledge Seeds

Acceptance:

- runbooks exist,
- ownership exists,
- historical incidents exist,
- business context exists.

### T14. Qdrant Indexing

Acceptance:

- documents are chunked,
- embeddings are generated,
- metadata is persisted.

### T15. Retrieval Service

Acceptance:

- returns compact, traceable top-k results.

## Module 6. Agent Runtime

### T16. Intake Agent

Acceptance:

- normalizes input and creates a canonical payload.

### T17. Routing Agent

Acceptance:

- applies low-cost rules and decides the path.

### T18. Triage Agent

Acceptance:

- returns severity, domain, ownership, confidence, and next step.

### T19. Response Agent

Acceptance:

- returns a short, useful user-facing response.

### T19b. Resolution Communication

Acceptance:

- resolution generates a short reporter-facing message,
- the message is persisted and queryable,
- the message stays aligned with ticket status.

## Module 7. Rules and Admin

### T20. YAML Bootstrap

Acceptance:

- initial rules are versioned in the repo.

### T21. Governance Surface

Acceptance:

- lists uploaded support context documents,
- allows adding `.txt`, `.pdf`, or `.json` context files,
- exposes assistant preset, tone, response length, and prompt controls,
- exposes active rules summary and ownership mapping summary,
- shows recent executions.

### T22. Reindexing

Acceptance:

- there is a manual action to reindex knowledge.

## Module 8. Observability and Security

### T23. OpenTelemetry and Prometheus

Acceptance:

- stage-level latency and traces are visible.

### T24. Basic Guardrails

Acceptance:

- file type and size validation,
- simple prompt injection filter,
- output schema validation.

### T25. Observability Surface

Acceptance:

- the demo can show recent metrics or traces without friction,
- recent runs are shown in a flat table,
- recent runs can be exported as CSV,
- each run stores a short persisted issue summary.

### T25b. Lifecycle Visibility

Acceptance:

- the demo can show a full run from incident creation through resolution,
- the run can be correlated across reporter, ops, admin, and observability surfaces.

## Module 9. Demo

### T26. Demo Mode

Acceptance:

- preloaded seed incidents,
- repeatable main scenario.

### T27. Demo Script and Video

Acceptance:

- there is a 3 to 5 minute walkthrough,
- visual evidence is defined,
- there is a final recording checklist.

### T28. Submission Readiness

Acceptance:

- `README.md` explains setup and lifecycle clearly,
- `DEMO.md` matches actual app behavior,
- `.env.example` exists,
- MIT license exists,
- the hero scenario includes resolution and reporter notification.
