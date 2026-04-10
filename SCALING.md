# Scaling

## Current Shape

The current implementation is optimized for local execution:

- Next.js web app
- FastAPI runtime
- PostgreSQL for operational state
- Qdrant for retrieval
- local evidence storage
- Prometheus and Grafana for telemetry

## Scale Path

The product can scale without changing the user flow:

1. Split web and API deployment targets
2. Move file storage to object storage
3. Replace notification mocks with managed email or messaging providers
4. Use managed PostgreSQL and managed Qdrant
5. Add background workers for heavier extraction and indexing
6. Partition routing and notification workloads behind queues

## Runtime Strategy

- keep deterministic rules cheap
- retrieve before expensive model calls
- use lightweight support clarification
- keep support context and assistant configuration editable through Governance
- reserve heavier multimodal reasoning for evidence extraction and triage
- persist telemetry for cost and debugging control

## Product Expansion

Natural next steps:

- SLA views and aging queues
- team-specific inboxes
- richer notification templates
- more integrations
- more granular routing domains and ownership logic
