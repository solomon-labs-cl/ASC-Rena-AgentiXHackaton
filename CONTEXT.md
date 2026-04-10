# CONTEXT.md

## Purpose

Executive summary for GPT 5.4 agents entering this repository.

Recommended reading order:

1. `CONTEXT.md`
2. `specs.md`
3. `ARCHITECTURE.md`
4. `PLAN.md`
5. `AGENTS.md`

## Document Relationships

- `specs.md` is the source of truth.
- `AGENTS.md` defines collaboration.
- `ARCHITECTURE.md` explains services and flows.
- `DECISIONS.md` fixes active assumptions.
- `PLAN.md` defines phases.
- `TASKS.md` defines execution by module.

## What We Are Building

A local-first hackathon solution on top of a fake e-commerce brand called `Luma Home`. The user reports an issue with text and a screenshot or log. The system uses rules, retrieval, and OpenAI API to classify the incident, create a visible ticket, move it through triage and resolution, and expose the final reporter update inside the product.

## Visible Product Areas

- `Overview`
- `Commerce`
- `Incident Queue`
- `Customer Updates`
- `Governance`
- `Observability`

## Current Stack

### Frontend

- Next.js
- React
- TypeScript
- Tailwind CSS

### Backend

- Python 3.11+
- FastAPI
- Python agent runtime
- OpenAI API client

### Data

- PostgreSQL
- Qdrant
- local storage

### Observability

- OpenTelemetry
- Prometheus
- Grafana or a similarly simple visible layer

### Infrastructure

- Docker Compose

## Hard Decisions Already Made

1. Python/FastAPI backend.
2. One runtime with conceptual agents.
3. Strong multimodality: text + image and text + log.
4. One vertical: premium home goods and living essentials.
5. The support widget in `Commerce` is chat-first and collects enough detail before creating an issue.
6. Incident Queue, Customer Updates, Governance, and Observability must all be visible in the demo.
7. The lifecycle must visibly continue through resolution and reporter communication.

## How the System Should Decide

1. Validate and apply low-cost rules.
2. Retrieve useful context.
3. Call the LLM when it clearly adds value.
4. Persist short reasoning rather than verbose chain-of-thought.
5. Persist traceability, metrics, and audit logs.

## What No Agent Should Do Here

- change the stack without a strong reason,
- add real integrations that do not materially improve the demo,
- fill the UI with instructional copy,
- turn the MVP into a bloated platform,
- hide critical decisions inside opaque prompts.

## Real Priorities

1. Functional end-to-end demo.
2. Credible storefront.
3. Convincing ticketing and governance.
4. Useful KB and visible rules.
5. Observability and guardrails.
6. Reporter-visible resolution communication.

## Success Criterion

The jury should perceive a real operational tool with strong product judgment and controlled AI, not a form with an automatic summary.
