# DEMO.md

## Purpose

This document packages the final demo flow: what to show, in what order, what to record, and which visual assets to capture.

## Demo Narrative

ASC helps operations teams triage customer-facing commerce incidents faster by combining multimodal evidence, retrieval, guardrails, rules, and explainable ticketing in one local-first product.

The strongest story is not "we built an agent." The strongest story is:

1. a realistic shopper issue happens inside a believable store,
2. the team receives a screenshot or log,
3. the system classifies it with business and operational context,
4. the right team gets a ticket with a recommended next step,
5. the ticket is resolved through a visible lifecycle,
6. the reporter receives a visible resolution update,
7. the reasoning remains visible in admin and observability views.

## Recommended Primary Scenario

`checkout failure with screenshot -> triage -> ticket -> dispatch -> resolution -> reporter update`

Why this is the hero flow:

- it is easy to understand in seconds,
- it naturally justifies multimodal evidence,
- it shows business impact clearly,
- it uses retrieval and routing in a strong way,
- it lets the judges see Incident Queue, Customer Updates, Governance, and Observability without changing the storyline.

## Demo Script

### Segment 1. Set the scene

Open `Commerce` and say:

"This is Luma Home, a realistic local commerce app. We are showing incident triage inside a product that feels real."

Show:

- catalog
- cart rail
- payment step
- support entry point

### Segment 2. Trigger the hero scenario

Open the support widget from the commerce flow.

Say:

"A customer reports that checkout failed after clicking Pay now. The assistant collects the missing details, accepts screenshot evidence, and opens the issue automatically."

Run the scenario.

### Segment 3. Show the response

Stay on the support widget and show:

- created ticket ID
- severity
- owner team
- runbook
- evidence findings
- why it was routed here
- confidence

Say:

"The system already normalized the issue, evaluated the screenshot, retrieved relevant context, and produced an explainable routing decision."

### Segment 4. Show Incident Queue

Open the ticket in `Incident Queue`.

Show:

- ticket summary
- status
- owner team
- dispatch record
- guardrail evidence
- timeline
- suggested next step

Move the ticket to `In Progress` and then `Resolved` to show lifecycle completion.

### Segment 5. Show Customer Updates

Open `Customer Updates`.

Show:

- the recipient or in-app channel
- the resolution subject
- the final customer-facing message

Say:

"The lifecycle is complete only when the reporter receives a visible update, so the product exposes that communication too."

### Segment 6. Show Governance

Open `Governance`.

Show:

- uploaded support context
- assistant preset and tone controls
- active routing rules
- ownership mappings
- resolved system prompt preview
- recent executions

Say:

"The system is maintainable. Support context and assistant behavior can be updated without code changes, and the active rules, ownership map, and recent executions remain easy to inspect."

### Segment 7. Show Observability

Open `Observability`.

Show:

- median runtime
- retrieval hits
- token usage
- estimated cost
- stage timings
- trace ID

Then optionally open Grafana and show the provisioned dashboard.

### Segment 8. Close with differentiation

Say:

"This is why the system is competitive in a hackathon setting: a real product surface, multimodal evidence, explainable routing, maintainable governance, and visible runtime behavior."

## Optional Secondary Scenarios

Use one of these only if time allows:

- `coupon-rejected-log`
- `media-gallery-timeout`
- `duplicate-order-log`
- `auth-session-lockout`

Recommended use:

- one screenshot case
- one log case

That is enough to prove multimodal breadth without diluting the main story.

## Recording Checklist

Before recording:

- Docker stack is up
- `Commerce`, `Incident Queue`, `Governance`, and `Observability` load cleanly
- `OPENAI_API_KEY` is valid
- demo scenarios respond from `/api/demo/scenarios`
- Grafana loads the provisioned dashboard
- browser tabs are pre-positioned
- system notifications are disabled
- terminal windows are either hidden or clean
- the recommended scenario has been tested once

During recording:

- keep the full story under 4 minutes
- zoom text to a readable size
- avoid typing long commands live if the UI path is enough
- narrate in terms of problem, decision, and impact
- do not spend time on internal implementation details before product value is clear

After recording:

- confirm the ticket ID is readable
- confirm the screenshot evidence is visible
- confirm the reporter update is visible
- confirm the admin execution list includes the demo scenario
- confirm observability metrics updated after the run

## Screenshot Plan

Capture these stills for the repo or submission page:

1. `Commerce`
   Show the catalog, cart rail, and support entry point.

2. `Commerce` support widget
   Show the conversational flow and the created tracking number.

3. `Incident Queue`
   Show one opened ticket with timeline, dispatch, and resolution.

4. `Customer Updates`
   Show the customer-facing resolution message.

5. `Governance`
   Show support context, assistant behavior, and execution history.

6. `Observability`
   Show runtime cards plus one detailed run.

7. `Grafana`
   Show the runtime overview dashboard.

## Video Plan

### Shot 1

Homepage or `Commerce` overview.

### Shot 2

Catalog, cart rail, and payment step.

### Shot 3

Open the support widget, provide order context, and attach `checkout-failure-screenshot`.

### Shot 4

Reporter result state with confidence and routing explanation.

### Shot 5

Open the created ticket in `Incident Queue`.

### Shot 6

Resolve the ticket, then open `Customer Updates`.

### Shot 7

Jump to `Governance` and highlight uploaded support context plus execution records.

### Shot 8

Open `Observability`.

### Shot 9

Optional final Grafana shot to reinforce live metrics and traces.

## Backup Plan

If the live OpenAI call is slow or intermittent:

- seed all demo scenarios first,
- use the pre-created ticket in `Incident Queue`,
- use `Customer Updates` to show the last successful resolution message,
- use `Governance` and `Observability` to show the previous successful run,
- keep one fallback log scenario ready.

## Final Delivery Checklist

- `README.md` explains setup and architecture clearly
- `DEMO.md` matches the actual app behavior
- demo assets are present under `data/demo/evidence`
- the hero scenario works from the UI through resolution and reporter notification
- screenshots are captured
- a short video script is rehearsed once end to end
