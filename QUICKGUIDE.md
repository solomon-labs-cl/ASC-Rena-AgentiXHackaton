# Quick Guide

## First Run

1. Copy the environment template:
   - `cp .env.example .env`
2. Set `OPENAI_API_KEY` in `.env`
3. Start everything:
   - `docker compose up --build`
4. Confirm the stack:
   - `docker compose ps`
   - `curl http://localhost:8000/health`
   - `curl -I http://localhost:3000`
5. Run the smoke test:
   - `./scripts/smoke-test.sh`

On first run, ASC bootstraps the relational schema, syncs seeded knowledge, and ensures one resolved lifecycle example is available if the queue is empty.

Use these URLs:

- Web: `http://localhost:3000`
- API docs: `http://localhost:8000/docs`
- Grafana: `http://localhost:3001`
- Prometheus: `http://localhost:9090`

## Recommended Demo Flow

1. Open `http://localhost:3000/store`
2. Add one or two products to the cart
3. Open the support widget from Commerce
4. In the chat, provide:
   - email
   - order number
   - what failed
5. Attach a screenshot or log file
6. Let ASC create the issue and capture the tracking number
7. Ask for the latest status in the same chat
8. Open `Incident Queue`
9. Use `Load featured issue` if you want to inject the primary checkout issue directly into the queue
10. Move the ticket through triage, in progress, and resolved
11. In the ticket modal, show the compact dispatch record, guardrail evidence, structured processing, and why-routed-here panel
12. Send a product note or customer email from the ticket detail
13. Open `Customer Updates`
14. Confirm the resolution communication is visible
15. Open `Governance`
16. Review support context, prompt controls, active rules, and ownership mappings
17. Review the execution trail
18. Open `Observability`
19. Review timings, retrieval, safety summary, retries, tokens, and cost

## Fast Smoke Test

Run the hero scenario directly:

```bash
curl -X POST http://localhost:8000/api/demo/scenarios/checkout-failure-screenshot/run
```

Then verify:

1. `Commerce` is reachable
2. `Incident Queue` contains the new ticket
3. `Customer Updates` is reachable
4. `Governance` shows support context, assistant controls, rules, and ownership visibility
5. `Observability` shows a new recent run

## Main Incident

- Checkout failure after payment submission
- Evidence: screenshot
- Expected owner: `Checkout Ops`

## Secondary Incident

- Promo code rejected during checkout
- Evidence: log
- Expected owner: `Promotions Ops`

## What Must Be Visible

- multimodal intake
- explainable routing
- ticket creation
- technical dispatch trail
- visible guardrail evidence
- visible structured validation evidence
- customer-facing resolution update
- observability and guardrails
