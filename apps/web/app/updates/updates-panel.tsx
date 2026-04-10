"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { listReporterUpdates, type ReporterUpdateRecord } from "../../lib/api";

type UpdatesPanelProps = {
  incidentId?: string;
  ticketId?: string;
  reporterEmail?: string;
};

const PENDING_TICKET_MODAL_KEY = "asc-open-ticket-from-updates";

function formatTimestamp(value: string) {
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit"
  }).format(new Date(value));
}

export function UpdatesPanel({ incidentId, ticketId, reporterEmail }: UpdatesPanelProps) {
  const router = useRouter();
  const [emailFilter, setEmailFilter] = useState(reporterEmail ?? "");
  const [updates, setUpdates] = useState<ReporterUpdateRecord[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  async function load(nextReporterEmail = emailFilter) {
    setLoading(true);
    setError("");
    try {
      const nextUpdates = await listReporterUpdates({
        incident_id: incidentId,
        ticket_id: ticketId,
        reporter_email: nextReporterEmail || undefined
      });
      setUpdates(nextUpdates);
      } catch (loadError) {
        setError(loadError instanceof Error ? loadError.message : "Failed to load customer updates.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load(reporterEmail ?? "");
  }, [incidentId, ticketId, reporterEmail]);

  function openTicketStepByStep(nextTicketId: string) {
    if (typeof window !== "undefined") {
      window.sessionStorage.setItem(PENDING_TICKET_MODAL_KEY, nextTicketId);
    }
    router.push("/ops");
  }

  return (
    <div className="grid gap-4">
      <div className="rounded-3xl border border-line bg-mist/60 p-4">
        <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
          <label className="grid gap-2 text-sm md:min-w-[20rem]">
            <span className="font-medium">Recipient</span>
            <input
              className="rounded-2xl border border-line bg-white p-3 outline-none transition focus:border-slate-400"
              placeholder="alex@luma.test"
              type="email"
              value={emailFilter}
              onChange={(event) => setEmailFilter(event.target.value)}
            />
          </label>
          <button
            className="rounded-full bg-ink px-5 py-3 text-sm font-medium text-white disabled:opacity-60"
            disabled={loading}
            onClick={() => void load()}
            type="button"
          >
            {loading ? "Loading" : "Refresh"}
          </button>
        </div>
      </div>

      {error ? <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">{error}</div> : null}

      <div className="grid gap-3">
        {updates.map((update) => (
          <article key={`${update.incident_id}-${update.created_at}`} className="rounded-3xl border border-line bg-white p-4">
            <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
              <div className="min-w-0">
                <div className="text-sm font-medium text-slate-950">{update.subject}</div>
                <div className="mt-1 flex flex-wrap gap-2 text-xs text-slate-500">
                  <span>{update.ticket_id}</span>
                  <span>{update.ticket_title}</span>
                  <span>{formatTimestamp(update.created_at)}</span>
                </div>
              </div>
              <div className="rounded-full bg-[#eefbf8] px-3 py-1 text-xs font-medium text-emerald-700">{update.ticket_status}</div>
            </div>

            <div className="mt-3 flex flex-wrap gap-2 text-xs text-slate-600">
              <span className="rounded-full bg-slate-100 px-3 py-1 capitalize">{update.channel.replace("_", " ")}</span>
              <span className="rounded-full bg-slate-100 px-3 py-1">{update.recipient ?? "In-app update only"}</span>
            </div>
            <div className="mt-3 rounded-2xl border border-line bg-slate-50 p-4 text-sm text-slate-700">{update.message}</div>
            <div className="mt-3 flex flex-wrap gap-2">
              <button
                className="rounded-full border border-line px-4 py-2 text-sm font-medium text-slate-700"
                onClick={() => openTicketStepByStep(update.ticket_id)}
                type="button"
              >
                Open ticket
              </button>
              <Link
                className="rounded-full border border-line px-4 py-2 text-sm font-medium text-slate-700"
                href={`/store?support=1&message=${encodeURIComponent(`Check ${update.ticket_id}`)}`}
              >
                Continue in support
              </Link>
            </div>
          </article>
        ))}

        {!updates.length && !loading ? (
          <div className="rounded-3xl border border-dashed border-line px-6 py-8 text-sm text-slate-500">
            No updates yet. Resolve a ticket to publish a customer-facing message.
          </div>
        ) : null}
      </div>
    </div>
  );
}
