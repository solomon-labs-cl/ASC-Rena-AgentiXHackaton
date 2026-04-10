# AGENTS-USE.md

## Purpose

Provide a judge-friendly summary of how ASC uses conceptual agents inside a single runtime.

## Runtime Shape

ASC does not split agents into separate services. It runs one Python-based runtime with structured agent responsibilities so the workflow remains fast, traceable, and easy to inspect locally.

## Agent Responsibilities

### Support Assistant

- greets the user once at the start of a new conversation,
- asks for the minimum missing details,
- runs only inside the embedded Commerce support widget,
- accepts text plus screenshot or log inside that widget,
- checks issue status when a tracking number is provided,
- creates an issue only when enough context exists,
- uses the active support context and prompt profile configured in `Governance`,
- runs with structured retry/timeout protection before falling back safely,
- keeps the conversation scoped to Luma Home support instead of general-purpose assistant tasks.

### Intake Agent

- normalizes the report,
- extracts structured incident fields,
- prepares the canonical payload for downstream processing.

### Evidence Agent

- interprets screenshot or log evidence,
- extracts compact operational signals,
- feeds those signals into retrieval and triage.

### Context Agent

- retrieves runbooks,
- retrieves ownership context,
- retrieves related incidents and business context.

### Triage Agent

- classifies domain,
- proposes severity,
- proposes owner team,
- proposes next action,
- returns compact explainability.

### Rule Engine

- applies deterministic validation,
- applies routing overrides,
- applies severity or escalation adjustments,
- records which rules influenced the result.

### Ticket Agent

- creates the operational ticket,
- records dispatch state and technical routing,
- maintains the incident timeline.

### Response Agent

- returns short reporter-facing language,
- supports the final customer-facing resolution message.

## Decision Policy

1. Validate input and apply cheap rules first.
2. Retrieve useful context before expensive reasoning.
3. Use the model where it adds visible value.
4. Validate structured outputs before persistence.
5. Persist explainability, audit events, and runtime telemetry.

## Model Configuration

Set model behavior with environment variables:

- `OPENAI_MODEL_MULTIMODAL`
- `OPENAI_MODEL_TRIAGE`
- `OPENAI_MODEL_EMBEDDINGS`

## What Judges Should Inspect

- `services/api/app/agents/`
- `services/api/app/services/runtime.py`
- `services/api/app/services/support_chat.py`
- `services/api/app/services/support_config.py`
- `services/api/app/services/bootstrap.py`
- `configs/rules/bootstrap.yaml`
- `configs/support/`
- `knowledge/seed/`
