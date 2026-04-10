"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import {
  getObservabilitySummary,
  listObservabilityRuns,
  type ObservabilityRunRecord,
  type ObservabilitySummary
} from "../../lib/api";

type SortKey =
  | "created_at"
  | "issue_summary"
  | "status"
  | "retrieval_backend"
  | "retrieval_hits"
  | "total_duration_ms"
  | "total_tokens"
  | "estimated_cost_usd";

type SortDirection = "asc" | "desc";

function formatTimestamp(value: string | null) {
  if (!value) {
    return "No runs yet";
  }

  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit"
  }).format(new Date(value));
}

function formatUsd(value: number) {
  return `$${value.toFixed(value >= 0.01 ? 4 : 6)}`;
}

function llmRetrySummary(run: ObservabilityRunRecord) {
  const attempts = run.llm_usage.reduce((max, entry) => Math.max(max, Number(entry.attempts ?? 1)), 1);
  const retriesUsed = run.llm_usage.reduce((total, entry) => total + Number(entry.retries_used ?? 0), 0);
  const timedOutStages = run.llm_usage.filter((entry) => Boolean(entry.timed_out)).map((entry) => String(entry.stage ?? "stage"));
  return { attempts, retriesUsed, timedOutStages };
}

function stageEntries(stageTimings: Record<string, number>) {
  return Object.entries(stageTimings)
    .filter(([stage]) => stage !== "total")
    .sort((left, right) => right[1] - left[1]);
}

function compareValues(left: string | number, right: string | number) {
  if (typeof left === "number" && typeof right === "number") {
    return left - right;
  }
  return String(left).localeCompare(String(right), undefined, { sensitivity: "base" });
}

function downloadCsv(rows: ObservabilityRunRecord[]) {
  const header = ["Date", "Summary", "Ticket", "Incident", "Status", "Backend", "Hits", "DurationMs", "Tokens", "CostUsd", "TraceId"];
  const lines = rows.map((row) =>
    [
      row.created_at,
      row.issue_summary ?? "",
      row.ticket_id ?? "",
      row.incident_id,
      row.status,
      row.retrieval_backend,
      row.retrieval_hits,
      row.total_duration_ms,
      row.total_tokens,
      row.estimated_cost_usd,
      row.trace_id
    ]
      .map((value) => `"${String(value).replace(/"/g, "\"\"")}"`)
      .join(",")
  );
  const blob = new Blob([[header.join(","), ...lines].join("\n")], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "asc-observability-runs.csv";
  link.click();
  URL.revokeObjectURL(url);
}

export function ObservabilityPanel() {
  const [summary, setSummary] = useState<ObservabilitySummary | null>(null);
  const [runs, setRuns] = useState<ObservabilityRunRecord[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);
  const [sortKey, setSortKey] = useState<SortKey>("created_at");
  const [sortDirection, setSortDirection] = useState<SortDirection>("desc");
  const [error, setError] = useState("");

  useEffect(() => {
    async function load() {
      try {
        const [nextSummary, nextRuns] = await Promise.all([getObservabilitySummary(), listObservabilityRuns()]);
        setSummary(nextSummary);
        setRuns(nextRuns);
        setSelectedRunId(nextRuns[0]?.incident_id ?? null);
      } catch (loadError) {
        setError(loadError instanceof Error ? loadError.message : "Failed to load observability data.");
      }
    }

    void load();
  }, []);

  const sortedRuns = useMemo(() => {
    const copy = [...runs];
    copy.sort((left, right) => {
      const leftValue =
        sortKey === "created_at"
          ? new Date(left.created_at).getTime()
          : sortKey === "issue_summary"
            ? left.issue_summary ?? left.ticket_title ?? left.incident_id
            : left[sortKey];
      const rightValue =
        sortKey === "created_at"
          ? new Date(right.created_at).getTime()
          : sortKey === "issue_summary"
            ? right.issue_summary ?? right.ticket_title ?? right.incident_id
            : right[sortKey];
      const result = compareValues(leftValue as string | number, rightValue as string | number);
      return sortDirection === "asc" ? result : -result;
    });
    return copy;
  }, [runs, sortDirection, sortKey]);

  const selectedRun = sortedRuns.find((run) => run.incident_id === selectedRunId) ?? sortedRuns[0] ?? null;

  function toggleSort(nextKey: SortKey) {
    if (sortKey === nextKey) {
      setSortDirection((current) => (current === "asc" ? "desc" : "asc"));
      return;
    }
    setSortKey(nextKey);
    setSortDirection(nextKey === "created_at" ? "desc" : "asc");
  }

  return (
    <div className="grid gap-6">
      {error ? <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">{error}</div> : null}

      <div className="rounded-[2rem] border border-line bg-white p-6">
        <div className="text-xs uppercase tracking-[0.22em] text-slate-500">Workflow Trace</div>
        <div className="mt-3 flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
          <div>
            <h1 className="text-2xl font-semibold tracking-tight text-slate-950">Operational telemetry</h1>
          </div>
          <div className="rounded-2xl border border-line bg-slate-50 px-4 py-3 text-sm text-slate-600">
            Last recorded run · {formatTimestamp(summary?.last_recorded_at ?? null)}
          </div>
        </div>

        <div className="mt-6 grid gap-3 md:grid-cols-2 xl:grid-cols-5">
          <div className="rounded-3xl border border-line p-4">
            <div className="text-xs uppercase tracking-[0.2em] text-slate-500">Median runtime</div>
            <div className="mt-3 text-2xl font-semibold text-slate-950">{summary?.median_duration_ms ?? 0} ms</div>
            <div className="mt-2 text-sm text-slate-500">Average {summary?.average_duration_ms ?? 0} ms</div>
          </div>
          <div className="rounded-3xl border border-line p-4">
            <div className="text-xs uppercase tracking-[0.2em] text-slate-500">Retrieval quality</div>
            <div className="mt-3 text-2xl font-semibold text-slate-950">{summary?.average_retrieval_hits ?? 0}</div>
            <div className="mt-2 text-sm text-slate-500">Average hits per incident</div>
          </div>
          <div className="rounded-3xl border border-line p-4">
            <div className="text-xs uppercase tracking-[0.2em] text-slate-500">Token volume</div>
            <div className="mt-3 text-2xl font-semibold text-slate-950">{summary?.total_tokens ?? 0}</div>
            <div className="mt-2 text-sm text-slate-500">{summary?.llm_backed_runs ?? 0} runs used live model calls</div>
          </div>
          <div className="rounded-3xl border border-line p-4">
            <div className="text-xs uppercase tracking-[0.2em] text-slate-500">Estimated cost</div>
            <div className="mt-3 text-2xl font-semibold text-slate-950">{formatUsd(summary?.average_estimated_cost_usd ?? 0)}</div>
            <div className="mt-2 text-sm text-slate-500">Average per incident</div>
          </div>
          <div className="rounded-3xl border border-line p-4">
            <div className="text-xs uppercase tracking-[0.2em] text-slate-500">Qdrant coverage</div>
            <div className="mt-3 text-2xl font-semibold text-slate-950">{summary?.qdrant_backed_runs ?? 0}</div>
            <div className="mt-2 text-sm text-slate-500">Runs backed by vector retrieval</div>
          </div>
        </div>
      </div>

      <div className="rounded-[2rem] border border-line bg-white p-6">
        <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
          <div>
            <div className="text-xs uppercase tracking-[0.22em] text-slate-500">Recent runs</div>
            <h2 className="mt-2 text-2xl font-semibold text-slate-950">Execution log</h2>
          </div>
          <div className="flex flex-wrap gap-2">
            <div className="rounded-2xl border border-line bg-slate-50 px-4 py-3 text-sm text-slate-600">
              {summary?.total_runs ?? runs.length} total runs
            </div>
            <button
              className="ui-button-secondary"
              onClick={() => downloadCsv(sortedRuns)}
              type="button"
            >
              Export CSV
            </button>
          </div>
        </div>

        <div className="mt-5 overflow-hidden rounded-3xl border border-line">
          <div className="overflow-x-auto">
            <table className="min-w-full border-collapse text-sm">
              <thead className="bg-slate-50 text-left text-xs uppercase tracking-[0.16em] text-slate-500">
                <tr>
                  {[
                    ["created_at", "Date"],
                    ["issue_summary", "Summary"],
                    ["status", "Status"],
                    ["retrieval_backend", "Backend"],
                    ["retrieval_hits", "Hits"],
                    ["total_duration_ms", "Runtime"],
                    ["total_tokens", "Tokens"],
                    ["estimated_cost_usd", "Cost"],
                    ["", ""]
                  ].map(([key, label]) => (
                    <th key={`${key}-${label}`} className="px-4 py-3 font-medium">
                      {key ? (
                        <button
                          className="inline-flex items-center gap-2 transition hover:text-slate-900"
                          onClick={() => toggleSort(key as SortKey)}
                          type="button"
                        >
                          {label}
                          {sortKey === key ? <span>{sortDirection === "asc" ? "↑" : "↓"}</span> : null}
                        </button>
                      ) : (
                        label
                      )}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {sortedRuns.map((run) => {
                  const active = selectedRun?.incident_id === run.incident_id;
                  return (
                    <tr
                      key={run.incident_id}
                      className={`group border-t border-line transition ${active ? "bg-slate-50" : "bg-white hover:bg-slate-50/70"}`}
                      onClick={() => setSelectedRunId(run.incident_id)}
                    >
                      <td className="px-4 py-3 whitespace-nowrap text-slate-600">{formatTimestamp(run.created_at)}</td>
                      <td className="max-w-[28rem] px-4 py-3">
                        <div className="font-medium text-slate-900">{run.issue_summary ?? run.ticket_title ?? "Issue summary unavailable"}</div>
                        <div className="mt-1 text-xs text-slate-500">
                          {run.ticket_id ?? "No ticket"} · {run.incident_id}
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <span className="rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-medium text-slate-700">{run.status}</span>
                      </td>
                      <td className="px-4 py-3 text-slate-600">{run.retrieval_backend}</td>
                      <td className="px-4 py-3 text-slate-600">{run.retrieval_hits}</td>
                      <td className="px-4 py-3 text-slate-600">{run.total_duration_ms} ms</td>
                      <td className="px-4 py-3 text-slate-600">{run.total_tokens}</td>
                      <td className="px-4 py-3 text-slate-600">{formatUsd(run.estimated_cost_usd)}</td>
                      <td className="px-4 py-3 text-right">
                        {run.ticket_id ? (
                          <Link
                            className="inline-flex rounded-full border border-line px-3 py-1.5 text-xs font-medium text-slate-700 opacity-0 transition group-hover:opacity-100 hover:border-slate-400 hover:bg-white"
                            href={`/ops?ticketId=${encodeURIComponent(run.ticket_id)}&modal=1`}
                            onClick={(event) => event.stopPropagation()}
                          >
                            View ticket
                          </Link>
                        ) : null}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {!sortedRuns.length ? (
            <div className="px-6 py-10 text-sm text-slate-500">Create an incident to populate runtime telemetry.</div>
          ) : null}
        </div>

        {selectedRun ? (
          <div className="mt-5 grid gap-4 xl:grid-cols-[1.1fr_0.9fr]">
            <div className="rounded-3xl bg-slate-50 p-4">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <div className="text-xs uppercase tracking-[0.18em] text-slate-500">Selected run</div>
                  <div className="mt-2 text-lg font-semibold text-slate-950">
                    {selectedRun.issue_summary ?? selectedRun.ticket_title ?? selectedRun.incident_id}
                  </div>
                  <div className="mt-1 text-sm text-slate-500">
                    {selectedRun.ticket_id ?? "No ticket"} · Trace {selectedRun.trace_id.slice(0, 12)}
                  </div>
                </div>
              </div>
              <div className="mt-4 space-y-3">
                {stageEntries(selectedRun.stage_timings).map(([stage, duration]) => (
                  <div key={stage}>
                    <div className="flex items-center justify-between text-sm text-slate-600">
                      <span>{stage.split("_").join(" ")}</span>
                      <span>{duration} ms</span>
                    </div>
                    <div className="mt-2 h-2 rounded-full bg-white">
                      <div
                        className="h-2 rounded-full bg-slate-900"
                        style={{ width: `${Math.min(100, Math.max(8, (duration / Math.max(selectedRun.total_duration_ms, 1)) * 100))}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-3xl bg-slate-50 p-4">
              <div className="text-xs uppercase tracking-[0.18em] text-slate-500">Model usage</div>
              <div className="mt-4 space-y-3">
                {selectedRun.llm_usage.length ? (
                  selectedRun.llm_usage.map((entry, index) => (
                    <div key={`${selectedRun.incident_id}-${index}`} className="rounded-2xl border border-white bg-white p-3 text-sm">
                      <div className="font-medium text-slate-900">{String(entry.stage ?? "stage")}</div>
                      <div className="mt-1 text-slate-600">{String(entry.model ?? "unknown model")}</div>
                      <div className="mt-2 text-slate-500">
                        {Number(entry.requests ?? 0)} req · {Number(entry.input_tokens ?? 0)} in · {Number(entry.output_tokens ?? 0)} out
                      </div>
                    </div>
                  ))
                ) : (
                  <div className="rounded-2xl border border-dashed border-line px-4 py-6 text-sm text-slate-500">
                    This run completed without model-backed reasoning.
                  </div>
                )}
              </div>
            </div>
          </div>
        ) : null}

        {selectedRun ? (
          <div className="mt-4 grid gap-4 xl:grid-cols-[0.95fr_1.05fr]">
            <div className="rounded-3xl bg-slate-50 p-4">
              <div className="text-xs uppercase tracking-[0.18em] text-slate-500">Safety summary</div>
              <div className="mt-3 flex flex-wrap gap-2 text-xs">
                <span className={`rounded-full px-3 py-1.5 font-medium ${selectedRun.safety_summary.validation_passed ? "bg-emerald-100 text-emerald-700" : "bg-slate-200 text-slate-700"}`}>
                  {selectedRun.safety_summary.validation_passed ? "Schema validation passed" : "Schema validation pending"}
                </span>
                <span className={`rounded-full px-3 py-1.5 font-medium ${selectedRun.safety_summary.suspicious_input ? "bg-amber-100 text-amber-700" : "bg-slate-200 text-slate-700"}`}>
                  {selectedRun.safety_summary.suspicious_input ? "Suspicious input flagged" : "No suspicious input"}
                </span>
                <span className="rounded-full bg-sky-100 px-3 py-1.5 font-medium text-sky-700">
                  {selectedRun.safety_summary.redaction_count} redactions
                </span>
                <span className="rounded-full bg-violet-100 px-3 py-1.5 font-medium text-violet-700">
                  {selectedRun.safety_summary.corrected_fields} corrected fields
                </span>
              </div>
              <div className="mt-4 flex flex-wrap gap-2 text-xs">
                <span className={`rounded-full px-3 py-1.5 font-medium ${selectedRun.processing_summary.normalized_intake_generated ? "bg-emerald-100 text-emerald-700" : "bg-slate-200 text-slate-700"}`}>
                  Intake normalized
                </span>
                <span className={`rounded-full px-3 py-1.5 font-medium ${selectedRun.processing_summary.evidence_extraction_validated ? "bg-sky-100 text-sky-700" : "bg-slate-200 text-slate-700"}`}>
                  Evidence validated
                </span>
                <span className={`rounded-full px-3 py-1.5 font-medium ${selectedRun.processing_summary.structured_triage_persisted ? "bg-amber-100 text-amber-700" : "bg-slate-200 text-slate-700"}`}>
                  Triage persisted
                </span>
              </div>
            </div>

            <div className="rounded-3xl bg-slate-50 p-4">
              <div className="text-xs uppercase tracking-[0.18em] text-slate-500">Execution reliability</div>
              <div className="mt-3 grid gap-3 md:grid-cols-3">
                <div className="rounded-2xl border border-white bg-white p-3">
                  <div className="text-xs uppercase tracking-[0.16em] text-slate-500">Attempts</div>
                  <div className="mt-2 text-xl font-semibold text-slate-950">{llmRetrySummary(selectedRun).attempts}</div>
                </div>
                <div className="rounded-2xl border border-white bg-white p-3">
                  <div className="text-xs uppercase tracking-[0.16em] text-slate-500">Retries used</div>
                  <div className="mt-2 text-xl font-semibold text-slate-950">{llmRetrySummary(selectedRun).retriesUsed}</div>
                </div>
                <div className="rounded-2xl border border-white bg-white p-3">
                  <div className="text-xs uppercase tracking-[0.16em] text-slate-500">Timeouts</div>
                  <div className="mt-2 text-xl font-semibold text-slate-950">{llmRetrySummary(selectedRun).timedOutStages.length}</div>
                </div>
              </div>
              <div className="mt-4 text-sm text-slate-600">
                {llmRetrySummary(selectedRun).timedOutStages.length
                  ? `Timed out stages: ${llmRetrySummary(selectedRun).timedOutStages.join(", ")}`
                  : "No model stage timed out during this run."}
              </div>
              <div className="mt-4">
                <div className="text-xs uppercase tracking-[0.16em] text-slate-500">Top context</div>
                <div className="mt-2 flex flex-wrap gap-2">
                  {selectedRun.top_context_sources.length ? (
                    selectedRun.top_context_sources.map((source) => (
                      <span key={`${selectedRun.incident_id}-${source}`} className="ui-chip">
                        {source}
                      </span>
                    ))
                  ) : (
                    <span className="text-sm text-slate-500">No context sources recorded for this run.</span>
                  )}
                </div>
              </div>
            </div>
          </div>
        ) : null}
      </div>
    </div>
  );
}
