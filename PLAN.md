# PLAN.md

## Purpose

Order execution so we can reach a winning demo without drift.

## Document Relationships

- `specs.md` defines what we are building.
- `ARCHITECTURE.md` defines how we are building it.
- `DECISIONS.md` defines what is already locked in.
- `TASKS.md` defines actionable module work.

## Planning Principle

End-to-end demo first. Governance, observability, and polish second. Anything that does not materially improve the demo should wait.

## Phases

### Phase 0. Alignment

Goal:

Lock documentation, architecture, naming, and narrative.

Deliverables:

- aligned docs,
- locked stack,
- module naming,
- map of seeds and incidents.

Done:

- no base docs contradict each other,
- there is a defined main demo scenario.

### Phase 1. Local Scaffold

Goal:

Set up the initial repository structure and local services.

Deliverables:

- `web` and `api` scaffold,
- Docker Compose,
- Postgres,
- Qdrant,
- baseline observability,
- `.env.example`.

Done:

- the structure exists,
- there is a health check,
- Compose reflects the target system.

### Phase 2. Commerce

Goal:

Build the fake e-commerce experience with real visual quality.

Deliverables:

- overview,
- commerce catalog,
- cart rail,
- checkout step,
- support entry point,
- seeded products.

Done:

- the store feels real,
- there is no placeholder copy.

### Phase 3. Embedded Support, Incident Queue, and Customer Updates

Goal:

Close the visible reporting and follow-up loop.

Deliverables:

- embedded support widget,
- `Incident Queue`,
- ticket detail,
- timeline,
- dispatch mock,
- `Customer Updates`,
- baseline persistence.

Done:

- an incident can become a visible ticket even if triage is still stubbed.

### Phase 4. Knowledge Base and Retrieval

Goal:

Add useful context before full triage.

Deliverables:

- seeded runbooks,
- ownership,
- historical incidents,
- initial Qdrant indexing,
- retrieval service.

Done:

- the system returns compact, relevant context.

### Phase 5. Triage Agent and Routing

Goal:

Connect OpenAI API, retrieval, and the rules layer.

Deliverables:

- agent runtime,
- structured output,
- severity,
- ownership,
- confidence,
- suggested next step.

Done:

- the checkout failure scenario works end to end.

### Phase 6. Governance and Controls

Goal:

Add operational governance.

Deliverables:

- support context uploads,
- assistant behavior controls,
- reindexing,
- processed incident review.

Done:

- an admin can update support context, tune the assistant behavior, and inspect executions.

### Phase 7. Observability, Guardrails, and Polish

Goal:

Close the demo with operational control and a strong narrative.

Deliverables:

- traces,
- metrics,
- approximate cost tracking,
- basic guardrails,
- demo mode,
- submission checklist,
- license and delivery docs,
- video assets and final checklist.

Done:

- the demo can be presented end to end without improvisation.

## Critical Path

1. Phase 0
2. Phase 1
3. Phase 2
4. Phase 3
5. Phase 4
6. Phase 5
7. Phase 6
8. Phase 7

## Recommended Parallelization

### Track A. Product and UX

- overview
- commerce
- embedded support widget
- ticket detail
- copy

### Track B. Backend and Runtime

- API
- schemas
- persistence
- agent runtime
- rule engine

### Track C. KB and Observability

- Qdrant
- seeds
- runbooks
- traces
- metrics

### Track D. Demo and QA

- seeded incidents
- resolution rehearsal
- reporter update verification
- docker first-run validation
- demo script
- acceptance checklist

## Main Risks

### 1. Multi-Agent Overengineering

Mitigation:

One runtime, conceptual agents only.

### 2. Noisy KB

Mitigation:

Strong metadata, short top-k, curated seeds.

### 3. Unconvincing UI

Mitigation:

Invest early in `Commerce` and `Incident Queue`.

### 4. Late Observability

Mitigation:

Instrument from Phase 1 onward.
