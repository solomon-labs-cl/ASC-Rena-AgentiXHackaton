# specs.md

## Status

This is the source-of-truth document for the project. If any other document conflicts with this one, `specs.md` wins.

## Document Relationships

- `AGENTS.md` defines how development agents should collaborate and how product agents are modeled.
- `CONTEXT.md` summarizes the current direction for daily work with GPT 5.4 agents.
- `ARCHITECTURE.md` details modules, services, contracts, and technical flows.
- `DECISIONS.md` records assumptions and decisions that should not be reopened casually.
- `PLAN.md` translates this specification into hackathon phases.
- `TASKS.md` breaks work down by module with acceptance criteria.

## Product Vision

We are building a local-first hackathon application that runs on top of a credible fake e-commerce brand called `Luma Home`. A user reports a problem with text and evidence. The system normalizes the incident, applies basic guardrails, queries business and operational knowledge, runs triage with OpenAI API, routes the case to the correct team, and creates a visible, explainable, traceable ticket within the same product.

The visible experience consists of seven product areas:

1. `Overview`
2. `Commerce`
3. embedded support widget inside `Commerce`
4. `Incident Queue`
5. `Customer Updates`
6. `Governance`
7. `Observability`

## Why This Can Win the Hackathon

The solution should stand out for five reasons:

1. The demo happens on a product that feels real.
2. The AI is controlled and explainable, not a black box.
3. Multimodal input is real and visible.
4. Knowledge and rules can be maintained without code changes.
5. The whole story can be explained in a short, visually strong demo.

## Problem Statement

Support and operations teams receive ambiguous incident reports with weak evidence and little business context. That leads to slow manual triage, poor routing, and low traceability.

This project solves that with a workflow that:

- receives a multimodal incident,
- normalizes the input,
- detects critical signals,
- retrieves runbooks, ownership, and similar incidents,
- classifies severity and domain,
- proposes the next action,
- creates a useful ticket,
- leaves evidence explaining why the system made that decision,
- progresses the ticket through handling and resolution,
- exposes a visible reporter update once the case is resolved.

## Users

### 1. Shopper or Reporter

Browses the store and reports a realistic issue.

### 2. Internal Operator

Reviews tickets in `Incident Queue`, changes status, and understands the classification.

### 3. Internal Admin

Maintains rules, ownership, runbooks, historical incidents, and executions through `Governance`.

### 4. Hackathon Jury

Needs to understand product value, control, and quality quickly, without lengthy explanation.

## Hackathon MVP Scope

### In Scope

- Local execution with Docker Compose.
- Frontend in Next.js, React, TypeScript, and Tailwind.
- Backend/API in Python 3.11+ with FastAPI.
- Orchestration with a Python-based agent runtime.
- OpenAI integration through the backend API layer.
- PostgreSQL for transactional persistence.
- Qdrant for local retrieval.
- Required multimodal input: text + image and text + log.
- Basic guardrails against prompt injection and invalid files.
- Declarative rules in YAML plus operational representation in PostgreSQL.
- `Incident Queue` as an integrated fake ticketing surface inside the main frontend.
- `Governance` for support context, assistant controls, active rules, ownership visibility, and reindexing.
- Real observability with logs, traces, metrics, and persisted audit events.
- A credible mock dispatch or notification flow to the responsible team.
- A visible customer-facing update surface after resolution.

### Out of Scope

- Real Jira, Slack, email, or PagerDuty integrations.
- Audio and video as first-class inputs.
- Automatic remediation on real systems.
- Enterprise authentication and advanced RBAC.
- Multi-tenancy.
- Fine-tuning.
- Cloud deployment.

## Required Stack

### Frontend

- Next.js
- React
- TypeScript
- Tailwind CSS

### Backend

- Python 3.11+
- FastAPI
- Pydantic
- SQLAlchemy
- Python agent runtime
- OpenAI API client

### Data

- PostgreSQL
- Qdrant
- local storage for attachments and documents

### Observability

- OpenTelemetry
- Prometheus
- Grafana or a similarly simple visible layer

### Local Infrastructure

- Docker Compose

## Explicit Product Decisions

### Decision 1. Python Backend

Python is the primary API and agent layer because it supports FastAPI cleanly and fits RAG, observability, and multimodal processing without unnecessary complexity.

### Decision 2. Pragmatic Multi-Agent Design

The system keeps a clear conceptual separation between intake, routing, retrieval, triage, ticketing, and response, but the MVP runs inside a single orchestration runtime. There will be no agent-level microservices.

### Decision 3. Narrow Multimodality

The MVP strongly supports:

- text + screenshot,
- text + log file.

That satisfies the challenge while keeping implementation realistic.

### Decision 4. Single Commerce Vertical

The fake store is `Luma Home`, focused on premium home goods and living essentials.

### Decision 5. Ticketing and Admin Are Core Product Surfaces

They are not side panels. They are necessary for the demo to feel like a real internal operations tool.

## Responsible AI and Guardrails

The solution should align with responsible AI in a simple but visible way:

- file validation by type and size,
- basic text sanitization,
- detection of obvious malicious instructions in reports and documents,
- context trimming before model calls,
- structured validation of model outputs,
- traceability for rules, retrieval, and final decisions,
- partial redaction of obvious secrets or credentials in logs and audit trails.

## UX/UI Direction

The app should feel sober, modern, lightweight, and trustworthy.

Principles:

- real commerce, not a disguised dashboard,
- clear visual hierarchy,
- generous spacing,
- soft borders,
- clean states,
- no unnecessary explanatory blocks,
- minimal, real product copy.

`Commerce` should feel commercial. `Incident Queue`, `Governance`, and `Observability` can feel more operational, but they must share a coherent visual identity.

## Required UX Writing

- Short titles.
- Precise labels.
- Verb-based buttons.
- Concrete states.
- No academic copy or meta-copy.

Valid examples:

- `Add to cart`
- `Pay now`
- `Attach screenshot`
- `Send report`
- `Ticket created`
- `Sent to Checkout Ops`
- `Suggested runbook`

## Fake Domain

### Brand

`Luma Home`

### Positioning

Premium home goods and living essentials.

### Initial Categories

- Kitchen
- Lighting
- Textiles
- Decor

### Catalog Seed

Between 12 and 16 products with:

- realistic name,
- price,
- stock,
- primary attribute,
- short description,
- one main image.

### Required Incident Seeds

1. Checkout returns error 500.
2. Coupon does not apply.
3. Cart resets unexpectedly.
4. Broken image on PDP.
5. Stock mismatch.
6. Variant cannot be selected.
7. Login fails after payment.
8. Catalog suffers extreme latency.

## Visible Product Areas

### 1. Overview

Must provide:

- a fast product summary,
- clear entry points into the main workflow,
- obvious links to the operational surfaces.

### 2. Commerce

Must provide:

- realistic product catalog,
- coherent prices, imagery, and categories,
- cart rail,
- payment step,
- a clear support entry point attached to the commerce flow.

### 3. Support Widget

Must support:

- chat-first intake,
- short problem description,
- screenshot or log attachment,
- clarification when key details are missing,
- tracking number creation only after enough context exists,
- status checks for existing issues.

### 4. Incident Queue

Must show:

- title,
- status,
- priority,
- owner team,
- evidence,
- incident summary,
- agent recommendation,
- activity or timeline,
- suggested runbook,
- similar incidents.

### 5. Customer Updates

Must show:

- recipient or delivery channel,
- subject and resolution message,
- a clear link back to the resolved ticket.

### 6. Governance

Must allow:

- uploading support context documents in `.txt`, `.pdf`, or `.json`,
- reviewing the indexed support context available to the support agent,
- adjusting assistant tone, response length, preset behavior, and prompt instructions,
- inspecting the active rules summary and ownership mapping summary,
- reviewing recent processed incidents and executions,
- reindexing support context when new material is added.

### 7. Observability

Must expose at least a simple view with:

- latency by stage,
- tool calls,
- approximate cost,
- recent traces,
- errors or fallbacks.

## Main Functional Flow

1. The user detects a problem in `Commerce`.
2. The user opens the support widget from `Commerce` and starts a conversational report with text plus a screenshot or log.
3. The API validates, persists, and normalizes the incident.
4. A basic input guardrail runs.
5. The runtime applies low-cost intake rules.
6. `Context Agent` queries Qdrant and PostgreSQL.
7. `Triage Agent` classifies severity, domain, ownership, and next action.
8. `Rule Engine` refines priority or routing when needed.
9. `Ticket Agent` creates the ticket in `Incident Queue`.
10. The system records a mock dispatch event to the responsible team.
11. `Response Agent` returns a clear response to the reporter.
12. An operator moves the ticket through `Triaged`, `In Progress`, and `Resolved` as work advances.
13. On resolution, the system emits a visible reporter update through `Customer Updates`.
14. Operators can add notes or send compact product and customer messages from ticket detail.
15. Everything is persisted, audited, and observable through `Governance` and `Observability`.

## Lifecycle Through Resolution

The MVP must visibly support this full path:

`issue reported -> triaged -> routed -> ticket created -> dispatched -> worked -> resolved -> reporter updated`

Required visible evidence:

- a ticket status change in `Incident Queue`,
- a timeline entry for dispatch and resolution,
- a customer-facing resolution message in `Customer Updates`,
- a matching audit trail in `Governance`,
- a matching run in `Observability`.

## Decision Strategy

### Rules First

Use rules for:

- validation,
- obvious incidents,
- severity escalation,
- requesting more context,
- clear routing overrides.

### Retrieval Next

Use retrieval for:

- runbooks,
- ownership mappings,
- historical incidents,
- business context,
- e-commerce domain context.

### LLM When It Adds Value

Use the model for:

- structured summaries,
- screenshot interpretation,
- final classification,
- short explanation,
- probable cause,
- suggested next step.

## Product Agents

### Intake Agent

Normalizes input and validates evidence.

### Routing Agent

Decides whether a low-cost path is sufficient or a full triage path is needed.

### Context Agent

Retrieves compact, relevant context from Qdrant and PostgreSQL.

### Triage Agent

Determines domain, severity, ownership, confidence, and probable cause.

### Rule Engine

Applies deterministic overrides and leaves a trace.

### Ticket Agent

Creates the ticket, activity timeline, and dispatch mock.

### Response Agent

Communicates receipt, classification, and next state back to the reporter.

### Maintenance Assistant

Helps admins understand rules, retrieval, and knowledge gaps.

## Knowledge Base

The KB must include at least:

- runbooks,
- ownership mappings,
- historical incidents,
- commerce domain information,
- auxiliary rules,
- business criticality context.

Each document must include metadata for filtering by:

- type,
- domain,
- team,
- validity,
- source,
- version.

## Fake Ticketing and Mock Notification

The fake ticketing system must feel real. Real Jira is unnecessary, but the experience must include:

- ticket ID,
- status,
- priority,
- owner team,
- short reasoning,
- evidence,
- timeline.

The system must also display a simulated notification or `Dispatch Queue` that makes the routing visible.

Once a ticket is resolved, the product must also display a reporter-facing resolution message. A real email provider is not required, but the communication must be visible in the app or in a visible mock channel.

## Hackathon Delivery Requirements

The repository must remain submission-ready with:

- local startup through `docker compose up --build`,
- `.env.example`,
- Dockerfiles for the running services,
- an MIT license,
- a clear `README.md`,
- a guided demo script in `DEMO.md`,
- a repeatable demo mode,
- enough seeded data to show the full lifecycle without manual setup.

## MVP vs Optional Extras

### Required MVP

- realistic e-commerce flow,
- multimodal intake,
- triage with retrieval and rules,
- visible ticket creation,
- visible dispatch mock,
- visible status progression,
- visible resolution,
- visible reporter update,
- visible observability,
- governance controls for support context, assistant behavior, rules visibility, ownership visibility, and knowledge.

### Optional Extras

- additional seeded scenarios beyond the hero path,
- richer Grafana dashboards,
- more advanced retrieval ranking,
- extra in-app analytics views,
- more polished reporter history experiences.

## Required Observability

Each incident must produce:

- structured logs,
- stage-level traces,
- latency metrics,
- token and approximate cost tracking,
- retrieval hit tracking,
- matched rules,
- persisted audit events.

## Architecture Principles

- Local-first.
- Demoable before perfect.
- One main backend.
- One main frontend.
- Human-readable YAML configuration.
- Strong persistence where needed.
- Clear separation between presentation, domain, AI, rules, and observability.

## MVP Acceptance Criteria

### Product

- The store feels real.
- An incident can be reported in under a minute.
- The generated ticket makes sense without extra explanation.

### AI

- Real multimodal input exists.
- A multimodal model is used.
- There is an explicit conceptual separation between intake, routing, context, triage, and closure.
- Basic prompt injection protection exists.

### Operations

- Admins can upload support context and tune assistant behavior without code changes.
- The team can inspect traceability and observability.
- A credible mock dispatch exists.

### Engineering

- Everything runs locally with Docker Compose.
- The repo is understandable.
- The documentation clearly explains each part.

## Demo Strategy

### Recommended Main Scenario

1. Browse `Luma Home` in `Commerce`.
2. Attempt to buy a featured product.
3. Open the support widget from `Commerce`.
4. Provide email, order number, issue description, and a checkout-failure screenshot.
5. Show issue creation, ticket ID, ownership, suggested runbook, and confidence.
6. Open the ticket in `Incident Queue`.
7. Show the mock dispatch to `Checkout Ops`.
8. Move the ticket to `Resolved`.
9. Open `Customer Updates` and show the customer-facing resolution message.
10. Open `Governance` and show the support context uploaded for the assistant, the active assistant preset, and the recent execution trail.
11. Show `Observability` with latency, traces, and cost.

### Short Secondary Scenario

A broken PDP image, to demonstrate a cheaper, more deterministic routing path.

## Operational Definition of Success

The project is successful if the jury sees a tool that feels ready to evolve into a real internal operations product, not a hollow prototype. It must clearly combine product judgment, responsible orchestration, useful retrieval, real observability, and a polished demo experience.
