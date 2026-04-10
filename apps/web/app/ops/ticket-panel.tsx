"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect, useMemo, useState, type KeyboardEvent } from "react";

import {
  addTicketNote,
  getTicket,
  listTickets,
  runDemoScenario,
  sendTicketCommunication,
  ticketConversationTranscriptUrl,
  updateTicketStatus,
  type TicketFilters,
  type TicketRecord,
  type TicketSeverity,
  type TicketStatus
} from "../../lib/api";

type TicketPanelProps = {
  ticketId?: string;
  modalView?: boolean;
};

const PENDING_TICKET_MODAL_KEY = "asc-open-ticket-from-updates";

type KanbanColumn = {
  key: "Triaged" | "In Progress" | "Resolved";
  label: string;
  statuses: TicketStatus[];
  empty: string;
};

const statusOptions: Array<TicketStatus | ""> = ["", "Open", "Triaged", "In Progress", "Resolved"];
const severityOptions: Array<TicketSeverity | ""> = ["", "Critical", "High", "Medium", "Low"];
const kanbanColumns: KanbanColumn[] = [
  { key: "Triaged", label: "Triaged", statuses: ["Open", "Triaged"], empty: "No triaged issues." },
  { key: "In Progress", label: "In Progress", statuses: ["In Progress"], empty: "No active work in progress." },
  { key: "Resolved", label: "Resolved", statuses: ["Resolved"], empty: "No resolved issues yet." }
];

function formatTimestamp(value: string) {
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit"
  }).format(new Date(value));
}

function eventLabel(eventType: string) {
  return eventType.split("_").join(" ");
}

function statusTone(status: TicketStatus) {
  if (status === "Resolved") {
    return "bg-[#eefbf8] text-emerald-700";
  }
  if (status === "In Progress") {
    return "bg-[#fff6e9] text-amber-700";
  }
  if (status === "Triaged") {
    return "bg-[#eef4ff] text-sky-700";
  }
  return "bg-slate-100 text-slate-700";
}

function severityDotTone(severity: TicketSeverity) {
  if (severity === "Critical") {
    return "text-rose-600";
  }
  if (severity === "High") {
    return "text-amber-500";
  }
  if (severity === "Medium") {
    return "text-sky-500";
  }
  return "text-emerald-500";
}

function SlackIcon() {
  return <img alt="" className="h-4 w-4" src="/slack-logo.png" />;
}

function MailIcon() {
  return (
    <svg aria-hidden="true" className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
      <rect x="3.5" y="5.5" width="17" height="13" rx="2.5" />
      <path d="m5 7 7 5 7-5" />
    </svg>
  );
}

function NoteIcon() {
  return (
    <svg aria-hidden="true" className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
      <path d="M7 4.5h7l4 4V19a1.5 1.5 0 0 1-1.5 1.5h-9A1.5 1.5 0 0 1 6 19V6A1.5 1.5 0 0 1 7.5 4.5Z" />
      <path d="M14 4.5V9h4.5" />
      <path d="M9 12h6M9 15.5h6" />
    </svg>
  );
}

function SlackBrandIcon() {
  return <img alt="" className="h-4 w-4" src="/slack-logo.png" />;
}

function eventIcon(eventType: string) {
  if (eventType === "team_notified") {
    return <SlackBrandIcon />;
  }
  if (eventType === "customer_emailed" || eventType === "reporter_notified") {
    return <MailIcon />;
  }
  if (eventType === "note_added") {
    return <NoteIcon />;
  }
  return <span className="block h-2.5 w-2.5 rounded-full bg-slate-300" />;
}

function timelineEventVisual(eventType: string) {
  if (eventType === "ticket_created") {
    return {
      marker: "🚨",
      tone: "bg-rose-50 text-rose-700 border-rose-100",
      label: "Reported",
    };
  }
  if (eventType === "team_notified") {
    return {
      marker: <SlackBrandIcon />,
      tone: "bg-[#f7f1ff] text-violet-700 border-violet-100",
      label: "Slack sent",
    };
  }
  if (eventType === "customer_emailed" || eventType === "reporter_notified") {
    return {
      marker: <MailIcon />,
      tone: "bg-sky-50 text-sky-700 border-sky-100",
      label: "Email sent",
    };
  }
  if (eventType === "note_added") {
    return {
      marker: <NoteIcon />,
      tone: "bg-amber-50 text-amber-700 border-amber-100",
      label: "Note added",
    };
  }
  return {
    marker: <span className="block h-2.5 w-2.5 rounded-full bg-slate-300" />,
    tone: "bg-slate-50 text-slate-700 border-line",
    label: eventLabel(eventType),
  };
}

function primaryAction(status: TicketStatus) {
  if (status === "Open" || status === "Triaged") {
    return { label: "Start work", value: "In Progress" as TicketStatus };
  }

  if (status === "In Progress") {
    return { label: "Resolve", value: "Resolved" as TicketStatus };
  }

  return null;
}

function isBoardVisibleStatus(status: TicketStatus) {
  return status === "Open" || status === "Triaged" || status === "In Progress" || status === "Resolved";
}

function TicketDetail({
  ticket,
  updatingStatus,
  onStatusChange,
  onTicketUpdate,
  onClose,
  statusNotice
}: {
  ticket: TicketRecord;
  updatingStatus: TicketStatus | null;
  onStatusChange: (status: TicketStatus) => Promise<void>;
  onTicketUpdate: (ticket: TicketRecord) => void;
  onClose: () => void;
  statusNotice: string;
}) {
  const nextAction = primaryAction(ticket.status);
  const [noteDraft, setNoteDraft] = useState("");
  const [openComposer, setOpenComposer] = useState<"slack" | "email" | "note" | null>(null);
  const [successState, setSuccessState] = useState<{ kind: "slack" | "email" | "note"; label: string } | null>(null);
  const [productMessage, setProductMessage] = useState(
    `Need product review for ${ticket.title.toLowerCase()}.\nObserved issue: ${ticket.summary}\nPlease confirm if any recent checkout or pricing changes could explain this behavior.`
  );
  const [customerMessage, setCustomerMessage] = useState(
    `We are reviewing ${ticket.title.toLowerCase()}. We will share another update as soon as we have the next status.`
  );
  const [actionError, setActionError] = useState("");
  const [busyAction, setBusyAction] = useState<"note" | "slack" | "email" | null>(null);
  const notes = ticket.events.filter((event) => event.type === "note_added");
  const communicationEvents = ticket.events.filter(
    (event) => event.type === "team_notified" || event.type === "customer_emailed" || event.type === "reporter_notified"
  );

  useEffect(() => {
    if (!successState) {
      return;
    }

    const timeout = window.setTimeout(() => {
      setSuccessState(null);
    }, 1800);

    return () => window.clearTimeout(timeout);
  }, [successState]);

  async function submitNote() {
    if (!noteDraft.trim()) {
      return;
    }
    try {
      setBusyAction("note");
      setActionError("");
      const updated = await addTicketNote(ticket.ticket_id, noteDraft.trim());
      setNoteDraft("");
      setOpenComposer(null);
      setSuccessState({ kind: "note", label: "Note added" });
      onTicketUpdate(updated);
    } catch (error) {
      setActionError(error instanceof Error ? error.message : "Failed to save note.");
    } finally {
      setBusyAction(null);
    }
  }

  async function submitSlack() {
    try {
      setBusyAction("slack");
      setActionError("");
      const updated = await sendTicketCommunication(ticket.ticket_id, {
        channel: "slack",
        recipient: "#product-team",
        subject: "Product visibility",
        message: productMessage.trim()
      });
      setOpenComposer(null);
      setSuccessState({ kind: "slack", label: "Slack message sent" });
      onTicketUpdate(updated);
    } catch (error) {
      setActionError(error instanceof Error ? error.message : "Failed to send Slack message.");
    } finally {
      setBusyAction(null);
    }
  }

  async function submitEmail() {
    try {
      setBusyAction("email");
      setActionError("");
      const updated = await sendTicketCommunication(ticket.ticket_id, {
        channel: "email",
        recipient: ticket.reporter_email ?? undefined,
        subject: "Status update",
        message: customerMessage.trim()
      });
      setOpenComposer(null);
      setSuccessState({ kind: "email", label: "Email sent" });
      onTicketUpdate(updated);
    } catch (error) {
      setActionError(error instanceof Error ? error.message : "Failed to send email.");
    } finally {
      setBusyAction(null);
    }
  }

  async function submitComposer(kind: "slack" | "email" | "note") {
    if (kind === "slack") {
      await submitSlack();
      return;
    }
    if (kind === "email") {
      await submitEmail();
      return;
    }
    await submitNote();
  }

  function onComposerKeyDown(event: KeyboardEvent<HTMLTextAreaElement>, kind: "slack" | "email" | "note") {
    if (event.key !== "Enter" || event.shiftKey) {
      return;
    }
    event.preventDefault();
    void submitComposer(kind);
  }

  return (
    <div className="relative max-h-[90vh] w-full max-w-5xl overflow-y-auto rounded-[2rem] border border-line bg-white p-5 shadow-[0_28px_90px_rgba(15,23,42,0.2)] sm:p-6">
      <div className="absolute right-4 top-4">
        <button className="ui-button-secondary" onClick={onClose} type="button">
          Close
        </button>
      </div>

      <div className="text-xs uppercase tracking-[0.22em] text-slate-500">Ticket Detail</div>
      <div className="mt-2 flex items-start justify-between gap-4 pr-24">
        <div>
          <h2 className="text-xl font-semibold text-slate-950">{ticket.title}</h2>
          <div className="mt-2 flex flex-wrap gap-2 text-xs text-slate-500">
            <span>{ticket.ticket_id}</span>
            <span>{ticket.domain}</span>
            <span>{ticket.owner_team}</span>
          </div>
        </div>
        <span className={`rounded-full px-3 py-1 text-xs font-medium ${statusTone(ticket.status)}`}>{ticket.status}</span>
      </div>

      <div className="mt-4 flex flex-wrap gap-2 text-sm">
        <span className="inline-flex items-center gap-2 rounded-full border border-line px-3 py-2 font-medium text-slate-700">
          <span className={`text-base leading-none ${severityDotTone(ticket.severity)}`}>●</span>
          {ticket.severity}
        </span>
        <span className="rounded-full border border-line px-3 py-2 font-medium text-slate-700">{ticket.owner_team}</span>
        <span className="rounded-full border border-line px-3 py-2 font-medium text-slate-700">
          {ticket.confidence.toFixed(2)} confidence
        </span>
        {ticket.affected_service ? (
          <span className="rounded-full border border-line px-3 py-2 font-medium text-slate-700">{ticket.affected_service}</span>
        ) : null}
        <a
          className="rounded-full border border-line px-3 py-2 font-medium text-slate-700 transition hover:border-slate-400 hover:bg-slate-50"
          href={ticketConversationTranscriptUrl(ticket.ticket_id)}
        >
          Evidence
        </a>
      </div>

      {statusNotice ? (
        <div className="mt-4 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">{statusNotice}</div>
      ) : null}
      {successState ? (
        <div className="success-flash mt-4 rounded-2xl border border-sky-200 bg-sky-50 px-4 py-3 text-sm text-sky-700">
          {successState.label}.
        </div>
      ) : null}
      {actionError ? <div className="mt-4 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{actionError}</div> : null}

      <div className="mt-5 grid gap-3 lg:grid-cols-[minmax(0,1fr)_auto] lg:items-start">
        <div className="rounded-2xl border border-line bg-mist/70 p-4 text-sm text-slate-700">
          <div className="font-medium text-slate-900">Next step</div>
          <div className="mt-2">{ticket.suggested_next_step}</div>
        </div>
        <div className="flex flex-wrap gap-2">
          {nextAction ? (
            <button
              className="ui-button-primary"
              disabled={updatingStatus !== null}
              onClick={() => void onStatusChange(nextAction.value)}
              type="button"
            >
              {updatingStatus === nextAction.value ? "Updating" : nextAction.label}
            </button>
          ) : null}
          {ticket.status === "Resolved" ? (
            <button
              className="ui-button-secondary"
              disabled={updatingStatus !== null}
              onClick={() => void onStatusChange("Open")}
              type="button"
            >
              Reopen
            </button>
          ) : null}
        </div>
      </div>

      <div className="mt-4 grid gap-3 lg:grid-cols-2">
        <div className="rounded-2xl border border-line bg-slate-50 p-4">
          <div className="text-xs uppercase tracking-[0.14em] text-slate-500">Technical dispatch</div>
          <div className="mt-2 flex flex-wrap items-center gap-2 text-sm text-slate-700">
            <span className="rounded-full border border-line bg-white px-3 py-1.5 font-medium">{ticket.dispatch.destination_team}</span>
            <span className="rounded-full border border-line bg-white px-3 py-1.5">{ticket.dispatch.channel}</span>
            <span className={`rounded-full px-3 py-1.5 font-medium ${statusTone(ticket.status)}`}>{ticket.dispatch.status}</span>
          </div>
          <div className="mt-3 text-sm text-slate-600">{ticket.dispatch.preview}</div>
          {ticket.dispatch.created_at ? (
            <div className="mt-2 text-xs text-slate-500">Recorded {formatTimestamp(ticket.dispatch.created_at)}</div>
          ) : null}
        </div>

        <div className="rounded-2xl border border-line bg-slate-50 p-4">
          <div className="text-xs uppercase tracking-[0.14em] text-slate-500">Guardrail evidence</div>
          <div className="mt-2 flex flex-wrap gap-2 text-xs">
            <span className={`rounded-full px-3 py-1.5 font-medium ${ticket.guardrails.output_validated ? "bg-emerald-100 text-emerald-700" : "bg-slate-200 text-slate-700"}`}>
              {ticket.guardrails.output_validated ? "Validated" : "Unchecked"}
            </span>
            <span className={`rounded-full px-3 py-1.5 font-medium ${ticket.guardrails.suspicious_input ? "bg-amber-100 text-amber-700" : "bg-slate-200 text-slate-700"}`}>
              {ticket.guardrails.suspicious_input ? "Suspicious input flagged" : "No suspicious input"}
            </span>
            {(ticket.guardrails.input_modified || ticket.guardrails.evidence_modified) ? (
              <span className="rounded-full bg-sky-100 px-3 py-1.5 font-medium text-sky-700">Sanitized before processing</span>
            ) : null}
            {ticket.guardrails.redaction_labels.length ? (
              <span className="rounded-full bg-rose-100 px-3 py-1.5 font-medium text-rose-700">
                Redactions: {ticket.guardrails.redaction_labels.join(", ")}
              </span>
            ) : null}
          </div>
          {ticket.guardrails.corrected_fields.length ? (
            <div className="mt-3 text-sm text-slate-600">
              Corrected fields: {ticket.guardrails.corrected_fields.join(", ")}
            </div>
          ) : (
            <div className="mt-3 text-sm text-slate-600">Structured validation completed without visible corrections.</div>
          )}
        </div>
      </div>

      <div className="mt-3 rounded-2xl border border-line bg-slate-50 p-4">
        <div className="text-xs uppercase tracking-[0.14em] text-slate-500">Structured processing</div>
        <div className="mt-2 flex flex-wrap gap-2 text-xs">
          <span className={`rounded-full px-3 py-1.5 font-medium ${ticket.structured_processing.normalized_intake_generated ? "bg-emerald-100 text-emerald-700" : "bg-slate-200 text-slate-700"}`}>
            {ticket.structured_processing.normalized_intake_generated ? "Normalized intake generated" : "Intake pending"}
          </span>
          <span className={`rounded-full px-3 py-1.5 font-medium ${ticket.structured_processing.evidence_extraction_validated ? "bg-sky-100 text-sky-700" : "bg-slate-200 text-slate-700"}`}>
            {ticket.structured_processing.evidence_extraction_validated ? "Evidence extraction validated" : "Evidence extraction pending"}
          </span>
          <span className={`rounded-full px-3 py-1.5 font-medium ${ticket.structured_processing.schema_validation_passed ? "bg-violet-100 text-violet-700" : "bg-slate-200 text-slate-700"}`}>
            {ticket.structured_processing.schema_validation_passed ? "Schema validation passed" : "Schema validation pending"}
          </span>
          <span className={`rounded-full px-3 py-1.5 font-medium ${ticket.structured_processing.triage_decision_persisted ? "bg-amber-100 text-amber-700" : "bg-slate-200 text-slate-700"}`}>
            {ticket.structured_processing.triage_decision_persisted ? "Structured decision persisted" : "Decision persistence pending"}
          </span>
        </div>
        {ticket.structured_processing.validation_notes.length ? (
          <div className="mt-3 text-sm text-slate-600">{ticket.structured_processing.validation_notes.join(" · ")}</div>
        ) : null}
      </div>

      <div className="mt-3 rounded-2xl border border-line bg-slate-50 p-4">
        <div className="text-xs uppercase tracking-[0.14em] text-slate-500">Why routed here</div>
        <div className="mt-3 grid gap-3 lg:grid-cols-3">
          <div>
            <div className="text-[11px] uppercase tracking-[0.12em] text-slate-500">Owner signal</div>
            <div className="mt-1 text-sm font-medium text-slate-900">{ticket.owner_team}</div>
          </div>
          <div>
            <div className="text-[11px] uppercase tracking-[0.12em] text-slate-500">Top context</div>
            <div className="mt-1 text-sm text-slate-700">{ticket.context_sources[0] ?? "No retrieved source recorded"}</div>
          </div>
          <div>
            <div className="text-[11px] uppercase tracking-[0.12em] text-slate-500">Related history</div>
            <div className="mt-1 text-sm text-slate-700">
              {ticket.similar_incidents.length ? `${ticket.similar_incidents.length} similar incidents found` : "No similar incidents matched"}
            </div>
          </div>
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          {ticket.applied_rules.length ? (
            ticket.applied_rules.map((rule) => (
              <span key={`${ticket.ticket_id}-${rule}`} className="ui-chip">
                {rule}
              </span>
            ))
          ) : (
            <span className="text-sm text-slate-500">No rule override changed the default route.</span>
          )}
        </div>
      </div>

      <div className="mt-5 grid gap-4">
        <div className="rounded-2xl border border-line p-4">
          <div className="text-xs uppercase tracking-[0.14em] text-slate-500">Summary</div>
          <div className="mt-2 text-sm text-slate-700">{ticket.summary}</div>
          <div className="mt-4 text-xs uppercase tracking-[0.14em] text-slate-500">Cause hypothesis</div>
          <div className="mt-2 text-sm text-slate-700">{ticket.probable_cause}</div>
          {ticket.reporter_notes ? (
            <>
              <div className="mt-4 text-xs uppercase tracking-[0.14em] text-slate-500">Reporter note</div>
              <div className="mt-2 text-sm text-slate-700">{ticket.reporter_notes}</div>
            </>
          ) : null}
        </div>

        <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
          <div className="rounded-2xl border border-line p-4">
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="text-sm font-medium text-slate-900">Notes and messages</div>
                <div className="mt-1 text-sm text-slate-500">Keep product handoff, customer status, and internal notes in one place.</div>
              </div>
              <div className="flex flex-wrap items-center justify-end gap-2">
                <button
                  className="ui-action-trigger"
                  onClick={() => setOpenComposer(openComposer === "slack" ? null : "slack")}
                  type="button"
                >
                  <SlackIcon />
                  Product
                </button>
                <button
                  className="ui-action-trigger"
                  disabled={!ticket.reporter_email}
                  onClick={() => setOpenComposer(openComposer === "email" ? null : "email")}
                  type="button"
                >
                  <MailIcon />
                  Customer
                </button>
                <button
                  className="ui-action-trigger"
                  onClick={() => setOpenComposer(openComposer === "note" ? null : "note")}
                  type="button"
                >
                  <NoteIcon />
                  Note
                </button>
              </div>
            </div>

            {openComposer === "slack" ? (
              <div className="fade-up mt-4 rounded-2xl border border-line bg-slate-50 p-3">
                <div className="mb-2 flex items-center justify-between gap-3 text-xs uppercase tracking-[0.14em] text-slate-500">
                  <span>Slack to #product-team</span>
                  <span>Press Enter to send</span>
                </div>
                <textarea
                  className="ui-textarea min-h-[110px] bg-white"
                  value={productMessage}
                  onChange={(event) => setProductMessage(event.target.value)}
                  onKeyDown={(event) => onComposerKeyDown(event, "slack")}
                />
                <div className="mt-3 flex justify-end">
                  <button
                    className="ui-button-secondary"
                    disabled={busyAction !== null || !productMessage.trim()}
                    onClick={() => void submitSlack()}
                    type="button"
                  >
                    {busyAction === "slack" ? "Sending" : "Send to product"}
                  </button>
                </div>
              </div>
            ) : null}

            {openComposer === "email" ? (
              <div className="fade-up mt-4 rounded-2xl border border-line bg-slate-50 p-3">
                <div className="mb-2 flex items-center justify-between gap-3 text-xs uppercase tracking-[0.14em] text-slate-500">
                  <span>{ticket.reporter_email ?? "Customer email unavailable"}</span>
                  <span>Press Enter to send</span>
                </div>
                <textarea
                  className="ui-textarea min-h-[110px] bg-white"
                  disabled={!ticket.reporter_email}
                  value={customerMessage}
                  onChange={(event) => setCustomerMessage(event.target.value)}
                  onKeyDown={(event) => onComposerKeyDown(event, "email")}
                />
                <div className="mt-3 flex justify-end">
                  <button
                    className="ui-button-secondary"
                    disabled={busyAction !== null || !ticket.reporter_email || !customerMessage.trim()}
                    onClick={() => void submitEmail()}
                    type="button"
                  >
                    {busyAction === "email" ? "Sending" : "Send email"}
                  </button>
                </div>
              </div>
            ) : null}

            {openComposer === "note" ? (
              <div className="fade-up mt-4 rounded-2xl border border-line bg-slate-50 p-3">
                <div className="mb-2 flex items-center justify-between gap-3 text-xs uppercase tracking-[0.14em] text-slate-500">
                  <span>Internal note</span>
                  <span>Press Enter to save</span>
                </div>
                <textarea
                  className="ui-textarea min-h-[110px] bg-white"
                  placeholder="Add context for the ticket history"
                  value={noteDraft}
                  onChange={(event) => setNoteDraft(event.target.value)}
                  onKeyDown={(event) => onComposerKeyDown(event, "note")}
                />
                <div className="mt-3 flex justify-end">
                  <button
                    className="ui-button-secondary"
                    disabled={busyAction !== null || !noteDraft.trim()}
                    onClick={() => void submitNote()}
                    type="button"
                  >
                    {busyAction === "note" ? "Saving" : "Add note"}
                  </button>
                </div>
              </div>
            ) : null}

            <div className="mt-4 space-y-3">
              {[...notes, ...communicationEvents]
                .sort((left, right) => new Date(right.created_at).getTime() - new Date(left.created_at).getTime())
                .map((event) => (
                  <div key={`${event.type}-${event.created_at}-${event.message}`} className="rounded-2xl bg-slate-50 p-3 text-sm text-slate-700">
                    <div className="flex items-center justify-between gap-3">
                      <div className="flex items-center gap-2 font-medium capitalize text-slate-900">
                        {eventIcon(event.type)}
                        <span>{eventLabel(event.type)}</span>
                      </div>
                      <div className="text-[11px] uppercase tracking-[0.12em] text-slate-500">{formatTimestamp(event.created_at)}</div>
                    </div>
                    <div className="mt-1.5">{event.message}</div>
                  </div>
                ))}
              {!notes.length && !communicationEvents.length ? (
                <div className="rounded-2xl border border-dashed border-line p-3 text-sm text-slate-500">
                  No internal notes or manual messages yet.
                </div>
              ) : null}
            </div>
          </div>

          <div className="rounded-2xl border border-line p-4">
            <div className="text-sm font-medium text-slate-900">Timeline</div>
            <div className="mt-4 space-y-3">
              {ticket.events.map((event) => (
                <div key={`${event.type}-${event.created_at}`} className="grid grid-cols-[28px_1fr] gap-3">
                  <div className="flex items-start justify-center pt-1.5">
                    {typeof timelineEventVisual(event.type).marker === "string" ? (
                      <span className="text-base leading-none">{timelineEventVisual(event.type).marker}</span>
                    ) : (
                      timelineEventVisual(event.type).marker
                    )}
                  </div>
                  <div className={`rounded-2xl border px-3 py-3 text-sm ${timelineEventVisual(event.type).tone}`}>
                    <div className="flex items-center justify-between gap-4">
                      <div className="font-medium">{timelineEventVisual(event.type).label}</div>
                      <div className="text-[11px] uppercase tracking-[0.12em] text-slate-500">{formatTimestamp(event.created_at)}</div>
                    </div>
                    <div className="mt-1.5">{event.message}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

      </div>
    </div>
  );
}

export function TicketPanel({ ticketId, modalView = false }: TicketPanelProps) {
  const router = useRouter();
  const pathname = usePathname();
  const [tickets, setTickets] = useState<TicketRecord[]>([]);
  const [selected, setSelected] = useState<TicketRecord | null>(null);
  const [detailOpen, setDetailOpen] = useState(Boolean(ticketId && modalView));
  const [filters, setFilters] = useState<TicketFilters>({
    status: "",
    severity: "",
    owner_team: "",
    domain: "",
    search: ""
  });
  const [error, setError] = useState("");
  const [updatingStatus, setUpdatingStatus] = useState<TicketStatus | null>(null);
  const [statusNotice, setStatusNotice] = useState("");
  const [launchingFeaturedIssue, setLaunchingFeaturedIssue] = useState(false);

  const ownerOptions = useMemo(
    () => Array.from(new Set(tickets.map((ticket) => ticket.owner_team))).sort(),
    [tickets]
  );
  const domainOptions = useMemo(
    () => Array.from(new Set(tickets.map((ticket) => ticket.domain))).sort(),
    [tickets]
  );

  const visibleTickets = useMemo(() => tickets.filter((ticket) => isBoardVisibleStatus(ticket.status)), [tickets]);

  const groupedTickets = useMemo(
    () =>
      kanbanColumns.map((column) => ({
        ...column,
        tickets: visibleTickets.filter((ticket) => column.statuses.includes(ticket.status))
      })),
    [visibleTickets]
  );

  async function loadBoard(nextFilters: TicketFilters, explicitTicketId?: string) {
    const nextTickets = await listTickets(nextFilters);
    setTickets(nextTickets);

    const nextSelectedId = explicitTicketId ?? selected?.ticket_id ?? ticketId;
    if (nextSelectedId) {
      try {
        const detail = await getTicket(nextSelectedId);
        setSelected(detail);
        return;
      } catch {
        // Fall through to first matching ticket.
      }
    }

    setSelected(nextTickets[0] ?? null);
  }

  useEffect(() => {
    async function load() {
      try {
        setError("");
        await loadBoard(filters, ticketId);
        setDetailOpen(Boolean(ticketId && modalView));
      } catch (loadError) {
        setError(loadError instanceof Error ? loadError.message : "Failed to load tickets.");
      }
    }

    void load();
  }, [ticketId, modalView, filters]);

  useEffect(() => {
    if (typeof window === "undefined" || ticketId || detailOpen || !tickets.length) {
      return;
    }

    const pendingTicketId = window.sessionStorage.getItem(PENDING_TICKET_MODAL_KEY);
    if (!pendingTicketId) {
      return;
    }

    window.sessionStorage.removeItem(PENDING_TICKET_MODAL_KEY);
    void selectTicket(pendingTicketId, true);
  }, [ticketId, detailOpen, tickets]);

  async function selectTicket(nextTicketId: string, openModal = true) {
    try {
      setError("");
      const detail = await getTicket(nextTicketId);
      setSelected(detail);
      if (openModal) {
        setDetailOpen(true);
      }
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : "Failed to load ticket.");
    }
  }

  async function onStatusChange(nextStatus: TicketStatus) {
    if (!selected) {
      return;
    }

    setUpdatingStatus(nextStatus);
    setError("");

    try {
      const note =
        nextStatus === "Resolved"
          ? "Resolved from Incident Queue."
          : nextStatus === "In Progress"
            ? "Ops acknowledged the incident and started work."
            : nextStatus === "Triaged"
              ? "Returned to triage queue."
              : "Ticket reopened for more investigation.";

      const updated = await updateTicketStatus(selected.ticket_id, nextStatus, note);
      setSelected(updated);
      if (nextStatus === "Resolved") {
        if (updated.reporter_email) {
          setStatusNotice(`Email sent to ${updated.reporter_email}.`);
        } else {
          setStatusNotice("Customer update published in the product.");
        }
      } else {
        setStatusNotice("");
      }
      await loadBoard(filters, updated.ticket_id);
      setDetailOpen(true);
    } catch (updateError) {
      setError(updateError instanceof Error ? updateError.message : "Failed to update status.");
    } finally {
      setUpdatingStatus(null);
    }
  }

  function onTicketUpdate(updated: TicketRecord) {
    setSelected(updated);
    setTickets((current) => current.map((ticket) => (ticket.ticket_id === updated.ticket_id ? updated : ticket)));
  }

  function closeDetail() {
    setDetailOpen(false);
    setStatusNotice("");
    if (modalView) {
      router.replace(pathname, { scroll: false });
    }
  }

  async function launchFeaturedIssue() {
    try {
      setLaunchingFeaturedIssue(true);
      setError("");
      const result = await runDemoScenario("checkout-failure-screenshot");
      await loadBoard(filters, result.ticket_id);
      setStatusNotice("Featured checkout incident loaded.");
      setDetailOpen(true);
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : "Failed to load the featured issue.");
    } finally {
      setLaunchingFeaturedIssue(false);
    }
  }

  return (
    <div className="grid gap-5">
      <div className="rounded-3xl border border-line bg-white p-4">
        <div className="mb-4 flex flex-col gap-4 xl:flex-row xl:items-start xl:justify-between">
          <div>
            <div className="text-xs uppercase tracking-[0.22em] text-slate-500">Incident Queue</div>
            <h2 className="mt-2 text-lg font-semibold text-slate-950">Operational board</h2>
          </div>
          <div className="flex flex-wrap items-start justify-end gap-2">
            <button
              className="ui-button-secondary"
              disabled={launchingFeaturedIssue}
              onClick={() => void launchFeaturedIssue()}
              type="button"
            >
              {launchingFeaturedIssue ? "Loading issue" : "Load featured issue"}
            </button>
            <div className="rounded-2xl bg-mist px-3 py-2 text-right text-sm text-slate-700">
              <div className="text-xs uppercase tracking-[0.16em] text-slate-500">Visible</div>
              <div className="mt-1 text-sm font-semibold">{visibleTickets.length}</div>
            </div>
          </div>
        </div>

        <div className="grid gap-3 rounded-3xl border border-line bg-mist/70 p-3 xl:grid-cols-[minmax(0,1fr)_auto_auto_auto_auto]">
          <input
            className="ui-input"
            placeholder="Search tickets"
            value={filters.search ?? ""}
            onChange={(event) => setFilters((current) => ({ ...current, search: event.target.value }))}
          />
          <select
            className="ui-select"
            value={filters.status ?? ""}
            onChange={(event) => setFilters((current) => ({ ...current, status: event.target.value as TicketStatus | "" }))}
          >
            {statusOptions.map((option) => (
              <option key={option || "all-status"} value={option}>
                {option || "All statuses"}
              </option>
            ))}
          </select>
          <select
            className="ui-select"
            value={filters.severity ?? ""}
            onChange={(event) => setFilters((current) => ({ ...current, severity: event.target.value as TicketSeverity | "" }))}
          >
            {severityOptions.map((option) => (
              <option key={option || "all-severity"} value={option}>
                {option || "All severities"}
              </option>
            ))}
          </select>
          <select
            className="ui-select"
            value={filters.owner_team ?? ""}
            onChange={(event) => setFilters((current) => ({ ...current, owner_team: event.target.value }))}
          >
            <option value="">All owners</option>
            {ownerOptions.map((option) => (
              <option key={option}>{option}</option>
            ))}
          </select>
          <select
            className="ui-select"
            value={filters.domain ?? ""}
            onChange={(event) => setFilters((current) => ({ ...current, domain: event.target.value }))}
          >
            <option value="">All domains</option>
            {domainOptions.map((option) => (
              <option key={option}>{option}</option>
            ))}
          </select>
        </div>

        {error ? <div className="mt-4 text-sm text-rose-600">{error}</div> : null}
      </div>

      <div className="grid gap-4 xl:grid-cols-3">
        {groupedTickets.map((column) => (
          <section key={column.key} className="rounded-3xl border border-line bg-white p-4">
            <div className="flex items-center justify-between gap-3">
              <div>
                <div className="text-xs uppercase tracking-[0.18em] text-slate-500">{column.label}</div>
                <div className="mt-1 text-lg font-semibold text-slate-950">{column.tickets.length}</div>
              </div>
              <span className={`rounded-full px-3 py-1 text-xs font-medium ${statusTone(column.key)}`}>{column.label}</span>
            </div>

            <div className="mt-4 space-y-3">
              {column.tickets.map((ticket) => (
                <button
                  key={ticket.ticket_id}
                  className="group block w-full rounded-2xl border border-line bg-white p-4 text-left transition hover:border-slate-300 hover:bg-slate-50"
                  onClick={() => void selectTicket(ticket.ticket_id, true)}
                  type="button"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <div className="truncate font-medium text-slate-950">{ticket.title}</div>
                      <div className="mt-1 text-xs text-slate-500">{ticket.ticket_id}</div>
                    </div>
                    <span className={`rounded-full px-2.5 py-1 text-[11px] font-medium ${statusTone(ticket.status)}`}>
                      {ticket.status === "Open" ? "New" : ticket.status}
                    </span>
                  </div>
                  <div className="mt-3 flex flex-wrap items-center gap-2 text-[11px] text-slate-600">
                    <span className={`rounded-full bg-slate-100 px-3 py-1 ${severityDotTone(ticket.severity)}`}>●</span>
                    <span className="rounded-full bg-slate-100 px-3 py-1">{ticket.owner_team}</span>
                    <span className="rounded-full bg-slate-100 px-3 py-1">{ticket.domain}</span>
                  </div>
                  <p className="mt-3 line-clamp-3 text-sm leading-6 text-slate-600">{ticket.summary}</p>
                </button>
              ))}

              {!column.tickets.length ? (
                <div className="rounded-2xl border border-dashed border-line p-6 text-sm text-slate-500">{column.empty}</div>
              ) : null}
            </div>
          </section>
        ))}
      </div>

      {detailOpen && selected ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/35 p-4 sm:p-6">
          <TicketDetail
            onClose={closeDetail}
            onStatusChange={onStatusChange}
            onTicketUpdate={onTicketUpdate}
            statusNotice={statusNotice}
            ticket={selected}
            updatingStatus={updatingStatus}
          />
        </div>
      ) : null}
    </div>
  );
}
