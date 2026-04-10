# ASC: Agent Support for Commerce

ASC: Agent Support for Commerce is a local-first incident intelligence platform built around a commerce source system. Teams can capture incidents with operational context and evidence, enrich them with knowledge retrieval, route them with explainable AI-assisted analysis, and track the full lifecycle through resolution and customer communication.

The primary workflow is:

1. A user reports an incident from the commerce-facing application.
2. The report enters ASC with text plus another evidence format such as an image or log.
3. The agent flow performs intake, multimodal evidence extraction, retrieval, triage, and routing.
4. A ticket is created in the operational queue and routed to the right team.
5. A technical notification path is recorded through the dispatch layer.
6. After resolution, ASC publishes a customer-facing update.

## Product Areas

- `Overview`
- `Commerce`
- `Incident Queue`
- `Customer Updates`
- `Governance`
- `Observability`

## Platform Capabilities

- Conversational incident capture from the Commerce support widget with multimodal evidence
- Context enrichment across uploaded support documents, runbooks, prior incidents, and knowledge sources
- AI-assisted intake, analysis, and routing with structured outputs
- Explainable routing with evidence, signals, rules, related incidents, visible dispatch records, and ticket-safe guardrail evidence
- Compact structured-processing evidence for normalized intake, evidence validation, schema validation, and persisted triage
- Lifecycle management from intake through resolution
- Customer-facing resolution updates
- Input guardrails, redaction, validation, and auditability with visible ticket-level evidence
- Workflow traces, token usage, latency, and estimated cost visibility

## Architecture Summary

### Frontend

- Next.js 15
- React 18
- TypeScript
- Tailwind CSS

### Backend

- Python 3.11+
- FastAPI
- Pydantic
- SQLAlchemy
- OpenAI-backed agent runtime

### Data and Infra

- PostgreSQL for incidents, tickets, audit events, governance state, and observability runs
- Qdrant for knowledge retrieval
- Local file storage for evidence
- Docker Compose for local orchestration

## Core Workflow

1. A shopper starts in `Commerce` and opens the support widget inside `Luma Home`.
2. The assistant collects the minimum case details, such as email, order number, problem description, and evidence.
3. Guardrails sanitize the input, redact obvious secrets, and flag suspicious content.
4. Evidence extraction and intake normalize the case.
5. Retrieval gathers operational context.
6. Rules and model-backed analysis determine ownership, severity, and next action.
7. The platform creates a routed ticket with explainability, dispatch state, and workflow trace data.
8. The ticket progresses through active work and resolution.
9. A customer-facing update is published when resolution is complete.

## Repository Map

- [specs.md](./specs.md)
- [ARCHITECTURE.md](./ARCHITECTURE.md)
- [DECISIONS.md](./DECISIONS.md)
- [PLAN.md](./PLAN.md)
- [TASKS.md](./TASKS.md)
- [AGENTS.md](./AGENTS.md)
- [AGENTS-USE.md](./AGENTS-USE.md)
- [DEMO.md](./DEMO.md)
- [QUICKGUIDE.md](./QUICKGUIDE.md)
- [SCALING.md](./SCALING.md)
- [QA_TESTS.md](./QA_TESTS.md)
- [LICENSE](./LICENSE)

## Quickstart

### Prerequisites

- Docker and Docker Compose
- An OpenAI API key

### Setup

1. Copy the environment template.

```bash
cp .env.example .env
```

2. Set at least:

- `OPENAI_API_KEY`
- optionally `OPENAI_MODEL_MULTIMODAL`
- optionally `OPENAI_MODEL_TRIAGE`
- optionally `OPENAI_MODEL_EMBEDDINGS`

3. Start the local stack.

```bash
docker compose up --build
```

The first build can take a few minutes because the web and API images are built locally.

4. Run the smoke test once the stack is healthy.

```bash
./scripts/smoke-test.sh
```

### First-run validation

Wait until all core services are healthy:

```bash
docker compose ps
```

Expected healthy services:

- `web`
- `api`
- `postgres`
- `qdrant`
- `prometheus`
- `grafana`

Then run:

```bash
curl http://localhost:8000/health
curl -I http://localhost:3000
curl http://localhost:6333/readyz
curl http://localhost:9090/-/healthy
curl http://localhost:3001/api/health
```

## Local URLs

- Web app: `http://localhost:3000`
- Incident Queue: `http://localhost:3000/ops`
- Customer updates: `http://localhost:3000/updates`
- Governance: `http://localhost:3000/admin`
- Observability: `http://localhost:3000/observability`
- API docs: `http://localhost:8000/docs`
- API health: `http://localhost:8000/health`
- API metrics: `http://localhost:8000/metrics`
- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3001`
- Qdrant: `http://localhost:6333`

## Suggested Validation

After booting the stack, verify:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/metrics
```

Then validate in the browser:

- the support widget in `Commerce` accepts a conversational incident report with text plus screenshot or log
- `Incident Queue` shows routing, explainability, compact dispatch evidence, compact guardrail evidence, and lifecycle state
- `Customer Updates` shows resolution communications
- `Governance` shows support context, prompt controls, active rules, ownership mappings, and recent executions
- `Observability` shows workflow telemetry

### Hero flow smoke test

You can trigger the main seeded scenario directly after boot:

```bash
curl -X POST http://localhost:8000/api/demo/scenarios/checkout-failure-screenshot/run
```

Expected result:

- a new incident and ticket are created
- the owner is `Checkout Ops`
- the ticket appears in `Incident Queue`
- the run appears in `Observability`
- the same featured issue can also be loaded from `Incident Queue`

## Submission Notes

- Local orchestration runs with `docker compose up --build`
- Service Dockerfiles live in `apps/web/Dockerfile` and `services/api/Dockerfile`
- Agent behavior and runtime policy are documented in `AGENTS.md` and `AGENTS-USE.md`
- The web container runs a production Next.js build using `npm ci` and `next start`
- OpenAI-backed agent calls use structured outputs with validation and bounded retry/timeout handling
- Ticket detail exposes compact structured-processing evidence for intake normalization, evidence extraction validation, schema validation, and persisted triage
- Model selection is controlled with:
  - `OPENAI_MODEL_MULTIMODAL`
  - `OPENAI_MODEL_TRIAGE`
  - `OPENAI_MODEL_EMBEDDINGS`
- Demo bootstrap is automatic:
  - knowledge sources are indexed at API startup
  - one resolved lifecycle example is seeded automatically if the queue is empty
  - the hero scenario is available through `/api/demo/scenarios`

## Startup Behavior

API startup performs a small set of intentional bootstrap tasks:

- initialize the relational schema,
- sync seeded knowledge into retrieval storage,
- ensure one resolved lifecycle example exists if the queue is empty.

These are deliberate first-run behaviors, not hidden manual setup requirements. The startup sequence is implemented through a dedicated bootstrap helper so the behavior stays explicit and predictable.

## Notes

- The product is designed for local execution first.
- Rotate any API keys used during development before publishing the repository.
