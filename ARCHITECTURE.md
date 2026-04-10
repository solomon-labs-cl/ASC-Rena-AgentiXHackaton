# ARCHITECTURE.md

## Purpose

Describe the implementable architecture of the MVP defined in `specs.md`.

## Document Relationships

- `specs.md` defines product and scope.
- `DECISIONS.md` records active assumptions.
- `PLAN.md` defines implementation order.
- `TASKS.md` maps work to modules.

## General Architecture

A compact, local-first, demo-first architecture:

- one Next.js frontend,
- one FastAPI backend,
- one Python agent runtime inside the backend,
- PostgreSQL for operational data,
- Qdrant for retrieval,
- local storage for attachments and documents,
- simple local observability.

## Runtime Services

### 1. `web`

Next.js app with:

- `Overview`
- `Commerce`
- `Incident Queue`
- `Customer Updates`
- `Governance`
- `Observability`

### 2. `api`

FastAPI service with:

- REST endpoints,
- attachment upload,
- rule engine,
- agent runtime,
- retrieval,
- ticketing,
- audit log,
- metrics.

### 3. `postgres`

Persistence for incidents, tickets, support issues, support context metadata, rules, ownership, audit events, and observability runs.

### 4. `qdrant`

Vector store for runbooks, ownership, historical incidents, and business context.

### 5. `otel-collector`

Receives and exports traces and metrics.

### 6. `prometheus`

Metrics collection.

### 7. `grafana`

Dashboards.

## Repository Structure

```text
.
├── apps/
│   └── web/
├── services/
│   └── api/
├── configs/
│   ├── agents/
│   ├── rules/
│   └── support/
├── knowledge/
│   └── seed/
├── data/
│   └── demo/
├── infra/
│   ├── grafana/
│   ├── otel/
│   └── prometheus/
├── storage/
└── storage_local/
```

## Backend Modules

### `app/api`

REST routers.

### `app/core`

Configuration, basic security, logging, and observability.

### `app/schemas`

Pydantic contracts.

### `app/services`

Domain services for:

- support chat,
- support issues,
- incidents,
- tickets,
- rules,
- support configuration,
- knowledge,
- retrieval,
- observability,
- dispatch.

### `app/agents`

Agent runtime components for:

- support,
- evidence extraction,
- intake,
- triage,
- observability summary.

## End-to-End Flow

```text
Commerce -> embedded support widget -> API
API -> guardrails -> rules preflight
-> Context Agent -> Triage Agent
-> Rule Engine -> Ticket Agent
-> Dispatch mock -> Response Agent
-> Incident Queue status progression -> resolution event -> customer update
-> Governance + Observability
```

## Startup Behavior

API startup intentionally performs three bootstrap steps so first-run local execution stays predictable:

- initialize relational tables,
- sync seeded knowledge into retrieval storage,
- create one resolved lifecycle example only when the queue is empty.

These steps are part of the normal local-first runtime and are not separate manual setup tasks. They are coordinated through `app/services/bootstrap.py` so startup behavior stays explicit and easy to review.

## Minimum API Contracts

### Support and Incidents

- `POST /api/support/chat`
- `POST /api/incidents`
- `GET /api/incidents/{incident_id}`
- `GET /api/incidents/{incident_id}/audit`

### Tickets

- `GET /api/tickets`
- `GET /api/tickets/{ticket_id}`
- `GET /api/tickets/{ticket_id}/conversation.txt`
- `PATCH /api/tickets/{ticket_id}/status`
- `POST /api/tickets/{ticket_id}/notes`
- `POST /api/tickets/{ticket_id}/communications`

### Reporter and Observability

- `GET /api/reporter-updates`
- `GET /api/observability/summary`
- `GET /api/observability/runs`

### Governance

- `GET /api/admin/rules`
- `PATCH /api/admin/rules/{rule_id}`
- `GET /api/admin/ownership`
- `GET /api/admin/incidents`
- `GET /api/admin/executions`
- `GET /api/admin/knowledge`
- `POST /api/admin/knowledge/reindex`
- `GET /api/admin/support-profile`
- `PATCH /api/admin/support-profile`
- `GET /api/admin/support-context`
- `POST /api/admin/support-context`

### Demo and System

- `GET /health`
- `GET /metrics`
- `GET /api/demo/scenarios`
- `POST /api/demo/scenarios/{scenario_id}/run`
- `POST /api/demo/seed`

## Main Data Model

- `incident`
- `incident_attachment`
- `ticket`
- `ticket_event`
- `support_issue`
- `rule`
- `team`
- `knowledge_source`
- `knowledge_chunk`
- `knowledge_index_run`
- `incident_observability_run`
- `audit_event`

## Rule Layer Strategy

Rule types:

- intake validation,
- severity override,
- routing override,
- request-more-context,
- close or resolve policy.

Bootstrap source:

- YAML in `configs/rules`

Operational state:

- PostgreSQL plus support-context files in `configs/support` and `storage`

## Retrieval Strategy

Logical retrieval domains:

- runbooks
- historical incidents
- ownership context
- business context
- uploaded support context

Recommended initial top-k:

- 6 total results,
- maximum 2 chunks per document,
- prioritize ownership and runbooks when domain signals are strong.

## OpenAI Strategy

### Multimodal Model

For screenshots and ambiguous evidence.

### Lower-Cost Structured Model

For short summaries, classification, and brief user-facing responses.

### Embeddings Model

For indexing and query embeddings.

Concrete model names must live in environment variables.

## Minimum Guardrails

- allowed file types,
- file size limit,
- basic file name and content sanitization,
- obvious prompt-injection detector,
- output schema validation,
- simple redaction of obvious secrets.

## Observability

### Minimum Metrics

- incident intake total,
- incident processing duration,
- retrieval hits,
- rule matches,
- ticket created total,
- agent run tokens,
- estimated agent cost,
- recent run summaries surfaced in-product.

### Minimum Traces

- upload,
- validation,
- rule evaluation,
- retrieval,
- model call,
- ticket creation,
- dispatch mock.

### Persisted Audit Trail

Each incident should store:

- original input,
- attachments,
- applied rules,
- retrieved context,
- final classification,
- resulting ticket.

## Deliberate Architecture Boundaries

- no dangerous shell-based actions inside the product,
- no real infrastructure remediation,
- no heavy knowledge graph,
- no distributed architecture that does not improve the MVP,
- no oversized tool surfaces for the hackathon build.
