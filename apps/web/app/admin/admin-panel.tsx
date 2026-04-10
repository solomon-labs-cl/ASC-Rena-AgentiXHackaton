"use client";

import { useEffect, useMemo, useRef, useState } from "react";

import {
  getSupportAssistantProfile,
  listOwnership,
  listRules,
  listExecutions,
  listSupportContextDocuments,
  updateSupportAssistantProfile,
  uploadSupportContextDocument,
  type ExecutionRecord,
  type OwnershipRecord,
  type RuleRecord,
  type SupportAssistantProfileRecord,
  type SupportContextDocumentRecord,
} from "../../lib/api";

type ProfileDraft = {
  active_preset_id: string;
  tone: string;
  response_length: string;
  extra_instructions: string;
  base_system_prompt_override: string;
};

function formatTimestamp(value: string) {
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit"
  }).format(new Date(value));
}

function formatSize(bytes: number) {
  if (bytes >= 1024 * 1024) {
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }
  if (bytes >= 1024) {
    return `${Math.round(bytes / 1024)} KB`;
  }
  return `${bytes} B`;
}

export function AdminPanel() {
  const [profile, setProfile] = useState<SupportAssistantProfileRecord | null>(null);
  const [draft, setDraft] = useState<ProfileDraft | null>(null);
  const [documents, setDocuments] = useState<SupportContextDocumentRecord[]>([]);
  const [executions, setExecutions] = useState<ExecutionRecord[]>([]);
  const [rules, setRules] = useState<RuleRecord[]>([]);
  const [ownership, setOwnership] = useState<OwnershipRecord[]>([]);
  const [error, setError] = useState("");
  const [toastMessage, setToastMessage] = useState("");
  const [uploading, setUploading] = useState(false);
  const [saving, setSaving] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    async function load() {
      try {
        const [nextProfile, nextDocuments, nextExecutions, nextRules, nextOwnership] = await Promise.all([
          getSupportAssistantProfile(),
          listSupportContextDocuments(),
          listExecutions(),
          listRules(),
          listOwnership()
        ]);
        setProfile(nextProfile);
        setDraft({
          active_preset_id: nextProfile.active_preset_id,
          tone: nextProfile.tone,
          response_length: nextProfile.response_length,
          extra_instructions: nextProfile.extra_instructions,
          base_system_prompt_override: nextProfile.base_system_prompt_override
        });
        setDocuments(nextDocuments);
        setExecutions(nextExecutions);
        setRules(nextRules);
        setOwnership(nextOwnership);
      } catch (loadError) {
        setError(loadError instanceof Error ? loadError.message : "Failed to load governance.");
      }
    }

    void load();
  }, []);

  useEffect(() => {
    if (!toastMessage) {
      return;
    }
    const timeout = window.setTimeout(() => setToastMessage(""), 2200);
    return () => window.clearTimeout(timeout);
  }, [toastMessage]);

  const activePreset = useMemo(
    () => profile?.presets.find((preset) => preset.preset_id === (draft?.active_preset_id ?? profile.active_preset_id)) ?? null,
    [profile, draft]
  );
  const enabledRules = useMemo(() => rules.filter((rule) => rule.enabled), [rules]);

  async function onUpload(file: File) {
    setUploading(true);
    setError("");
    try {
      const created = await uploadSupportContextDocument(file);
      setDocuments((current) => [created, ...current]);
    } catch (uploadError) {
      setError(uploadError instanceof Error ? uploadError.message : "Failed to upload support context.");
    } finally {
      setUploading(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  }

  async function onSave() {
    if (!draft) {
      return;
    }

    setSaving(true);
    setError("");
    try {
      const nextProfile = await updateSupportAssistantProfile(draft);
      setProfile(nextProfile);
      setDraft({
        active_preset_id: nextProfile.active_preset_id,
        tone: nextProfile.tone,
        response_length: nextProfile.response_length,
        extra_instructions: nextProfile.extra_instructions,
        base_system_prompt_override: nextProfile.base_system_prompt_override
      });
      setToastMessage("Behavior saved");
    } catch (saveError) {
      setError(saveError instanceof Error ? saveError.message : "Failed to save assistant settings.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="grid gap-6">
      {toastMessage ? (
        <div className="fixed right-6 top-6 z-50 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-700 shadow-[0_18px_40px_rgba(15,23,42,0.08)]">
          {toastMessage}
        </div>
      ) : null}
      {error ? <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">{error}</div> : null}

      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-3xl border border-line bg-white p-4">
          <div className="text-xs uppercase tracking-[0.18em] text-slate-500">Context files</div>
          <div className="mt-3 text-2xl font-semibold text-slate-950">{documents.length}</div>
          <div className="mt-2 text-sm text-slate-500">Active assistant knowledge sources</div>
        </div>
        <div className="rounded-3xl border border-line bg-white p-4">
          <div className="text-xs uppercase tracking-[0.18em] text-slate-500">Routing rules</div>
          <div className="mt-3 text-2xl font-semibold text-slate-950">{enabledRules.length}</div>
          <div className="mt-2 text-sm text-slate-500">Enabled deterministic controls</div>
        </div>
        <div className="rounded-3xl border border-line bg-white p-4">
          <div className="text-xs uppercase tracking-[0.18em] text-slate-500">Ownership map</div>
          <div className="mt-3 text-2xl font-semibold text-slate-950">{ownership.length}</div>
          <div className="mt-2 text-sm text-slate-500">Teams available for routing</div>
        </div>
        <div className="rounded-3xl border border-line bg-white p-4">
          <div className="text-xs uppercase tracking-[0.18em] text-slate-500">Recent executions</div>
          <div className="mt-3 text-2xl font-semibold text-slate-950">{executions.length}</div>
          <div className="mt-2 text-sm text-slate-500">Latest auditable workflow events</div>
        </div>
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.1fr_0.9fr]">
        <section className="rounded-3xl border border-line bg-white p-5">
          <div className="flex items-start justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-[0.22em] text-slate-500">Support knowledge</div>
              <h1 className="mt-2 text-xl font-semibold">Agent context files</h1>
              <p className="mt-2 text-sm text-slate-500">
                Upload text, PDF, or JSON files. This is the lightweight control plane for the assistant’s active business context.
              </p>
            </div>
            <label className="ui-button-primary cursor-pointer">
              {uploading ? "Uploading" : "Upload file"}
              <input
                ref={fileInputRef}
                accept=".txt,.md,.json,.pdf"
                className="hidden"
                disabled={uploading}
                onChange={(event) => {
                  const file = event.target.files?.[0];
                  if (file) {
                    void onUpload(file);
                  }
                }}
                type="file"
              />
            </label>
          </div>

          <div className="mt-5 overflow-hidden rounded-3xl border border-line">
            <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-line text-sm table-fixed">
              <thead className="bg-slate-50 text-left text-xs uppercase tracking-[0.16em] text-slate-500">
                <tr>
                  <th className="w-[24%] px-4 py-3 font-medium">File</th>
                  <th className="w-[14%] px-4 py-3 font-medium">Type</th>
                  <th className="w-[18%] px-4 py-3 font-medium">Added</th>
                  <th className="px-4 py-3 font-medium">Summary</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line bg-white">
                {documents.map((document) => (
                  <tr key={document.document_id}>
                    <td className="px-4 py-4 align-top">
                      <div className="break-words font-medium text-slate-900">{document.title}</div>
                      <div className="mt-1 break-all text-xs text-slate-500">{document.file_name}</div>
                    </td>
                    <td className="px-4 py-4 align-top">
                      <div className="ui-chip">
                        {document.file_type.toUpperCase()}
                      </div>
                      <div className="mt-2 text-xs text-slate-500">{formatSize(document.size_bytes)}</div>
                    </td>
                    <td className="px-4 py-4 align-top text-slate-600">{formatTimestamp(document.uploaded_at)}</td>
                    <td className="px-4 py-4 align-top text-slate-600">
                      <div className="break-words leading-6">{document.snippet}</div>
                      <div className="mt-2 flex flex-wrap gap-2">
                        {document.tags.map((tag) => (
                          <span
                            key={`${document.document_id}-${tag}`}
                            className="ui-chip"
                          >
                            {tag}
                          </span>
                        ))}
                      </div>
                    </td>
                  </tr>
                ))}
                {!documents.length ? (
                  <tr>
                    <td className="px-4 py-8 text-sm text-slate-500" colSpan={4}>
                      Upload the first support context document to guide the assistant.
                    </td>
                  </tr>
                ) : null}
              </tbody>
            </table>
            </div>
          </div>
        </section>

        <section className="rounded-3xl border border-line bg-white p-5">
          <div className="text-xs uppercase tracking-[0.22em] text-slate-500">Assistant behavior</div>
          <h2 className="mt-2 text-xl font-semibold">Prompt controls</h2>
          <p className="mt-2 text-sm text-slate-500">
            Adjust the active preset, response style, and base instructions that shape the support assistant at runtime.
          </p>

          {draft && profile ? (
            <div className="mt-5 grid gap-4">
              <label className="grid gap-2 text-sm">
                <span className="font-medium">Preset</span>
                <select
                  className="ui-select"
                  value={draft.active_preset_id}
                  onChange={(event) => setDraft((current) => (current ? { ...current, active_preset_id: event.target.value } : current))}
                >
                  {profile.presets.map((preset) => (
                    <option key={preset.preset_id} value={preset.preset_id}>
                      {preset.name}
                    </option>
                  ))}
                </select>
                <span className="text-xs text-slate-500">{activePreset?.description}</span>
              </label>

              <div className="grid gap-4 md:grid-cols-2">
                <label className="grid gap-2 text-sm">
                  <span className="font-medium">Tone</span>
                  <input
                    className="ui-input"
                    value={draft.tone}
                    onChange={(event) => setDraft((current) => (current ? { ...current, tone: event.target.value } : current))}
                  />
                </label>
                <label className="grid gap-2 text-sm">
                  <span className="font-medium">Response length</span>
                  <select
                    className="ui-select"
                    value={draft.response_length}
                    onChange={(event) => setDraft((current) => (current ? { ...current, response_length: event.target.value } : current))}
                  >
                    {["Brief", "Balanced", "Detailed"].map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                </label>
              </div>

              <label className="grid gap-2 text-sm">
                <span className="font-medium">Extra instructions</span>
                <textarea
                  className="ui-textarea min-h-28"
                  value={draft.extra_instructions}
                  onChange={(event) =>
                    setDraft((current) => (current ? { ...current, extra_instructions: event.target.value } : current))
                  }
                />
              </label>

              <label className="grid gap-2 text-sm">
                <span className="font-medium">System prompt</span>
                <textarea
                  className="ui-textarea min-h-56 font-mono text-xs"
                  value={draft.base_system_prompt_override || activePreset?.base_system_prompt || ""}
                  onChange={(event) =>
                    setDraft((current) => (current ? { ...current, base_system_prompt_override: event.target.value } : current))
                  }
                />
              </label>

              <details className="rounded-2xl border border-line bg-slate-50 px-4 py-3">
                <summary className="cursor-pointer text-sm font-medium text-slate-700">Resolved prompt preview</summary>
                <pre className="mt-3 whitespace-pre-wrap text-xs leading-6 text-slate-600">{profile.resolved_system_prompt}</pre>
              </details>

              <div className="flex justify-end">
                <button
                  className="ui-button-primary"
                  disabled={saving}
                  onClick={() => void onSave()}
                  type="button"
                >
                  {saving ? "Saving" : "Save behavior"}
                </button>
              </div>
            </div>
          ) : (
            <div className="mt-5 rounded-2xl border border-dashed border-line p-4 text-sm text-slate-500">
              Loading assistant settings.
            </div>
          )}
        </section>
      </div>

      <section className="rounded-3xl border border-line bg-white p-5">
        <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
            <div>
              <div className="text-xs uppercase tracking-[0.22em] text-slate-500">Routing governance</div>
              <h2 className="mt-2 text-xl font-semibold">Rules and ownership</h2>
            <p className="mt-2 text-sm text-slate-500">Inspect the compact routing layer: active rules, owner coverage, and the teams available to receive escalations.</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <div className="ui-chip">{enabledRules.length} enabled rules</div>
            <div className="ui-chip">{ownership.length} owner teams</div>
          </div>
        </div>

        <div className="mt-5 grid gap-5 xl:grid-cols-[1.15fr_0.85fr]">
          <div className="overflow-hidden rounded-3xl border border-line">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-line text-sm table-fixed">
                <thead className="bg-slate-50 text-left text-xs uppercase tracking-[0.16em] text-slate-500">
                  <tr>
                    <th className="w-[22%] px-4 py-3 font-medium">Rule</th>
                    <th className="w-[12%] px-4 py-3 font-medium">Priority</th>
                    <th className="w-[14%] px-4 py-3 font-medium">State</th>
                    <th className="px-4 py-3 font-medium">Effect</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line bg-white">
                  {rules.map((rule) => (
                    <tr key={rule.rule_id}>
                      <td className="px-4 py-4 align-top">
                        <div className="font-medium text-slate-900">{rule.kind}</div>
                        <div className="mt-1 text-xs text-slate-500">{rule.rule_id}</div>
                      </td>
                      <td className="px-4 py-4 align-top text-slate-600">{rule.priority}</td>
                      <td className="px-4 py-4 align-top">
                        <span className={rule.enabled ? "ui-chip bg-emerald-50 text-emerald-700" : "ui-chip bg-slate-100 text-slate-600"}>
                          {rule.enabled ? "Enabled" : "Disabled"}
                        </span>
                      </td>
                      <td className="px-4 py-4 align-top text-slate-600">
                        <div className="break-words">{Object.entries(rule.then).map(([key, value]) => `${key}: ${String(value)}`).join(" · ") || "No override"}</div>
                      </td>
                    </tr>
                  ))}
                  {!rules.length ? (
                    <tr>
                      <td className="px-4 py-8 text-sm text-slate-500" colSpan={4}>
                        No routing rules available.
                      </td>
                    </tr>
                  ) : null}
                </tbody>
              </table>
            </div>
          </div>

          <div className="rounded-3xl border border-line p-4">
            <div className="text-sm font-medium text-slate-900">Ownership map</div>
            <div className="mt-4 space-y-3">
              {ownership.map((record) => (
                <div key={record.team_name} className="rounded-2xl bg-slate-50 p-3">
                  <div className="font-medium text-slate-900">{record.team_name}</div>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {record.domains.map((domain) => (
                      <span key={`${record.team_name}-${domain}`} className="ui-chip">
                        {domain}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
              {!ownership.length ? (
                <div className="rounded-2xl border border-dashed border-line p-4 text-sm text-slate-500">
                  Ownership mappings are not available.
                </div>
              ) : null}
            </div>
          </div>
        </div>
      </section>

      <section className="rounded-3xl border border-line bg-white p-5">
        <div className="text-xs uppercase tracking-[0.22em] text-slate-500">Recent execution trail</div>
        <h2 className="mt-2 text-xl font-semibold">Latest agent activity</h2>
        <p className="mt-2 text-sm text-slate-500">Review the most recent auditable workflow events without leaving the governance surface.</p>
        <div className="mt-5 overflow-hidden rounded-3xl border border-line">
          <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-line text-sm table-fixed">
            <thead className="bg-slate-50 text-left text-xs uppercase tracking-[0.16em] text-slate-500">
              <tr>
                <th className="w-[18%] px-4 py-3 font-medium">Incident</th>
                <th className="w-[18%] px-4 py-3 font-medium">Event</th>
                <th className="px-4 py-3 font-medium">Summary</th>
                <th className="w-[18%] px-4 py-3 font-medium">Time</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line bg-white">
              {executions.map((execution) => (
                <tr key={`${execution.incident_id}-${execution.event_type}-${execution.created_at}`}>
                  <td className="px-4 py-4 align-top font-medium text-slate-900 break-words">{execution.ticket_id ?? execution.incident_id}</td>
                  <td className="px-4 py-4 align-top text-slate-600 break-words">{execution.event_type}</td>
                  <td className="px-4 py-4 align-top text-slate-600 break-words">{execution.summary}</td>
                  <td className="px-4 py-4 align-top text-slate-500">{formatTimestamp(execution.created_at)}</td>
                </tr>
              ))}
              {!executions.length ? (
                <tr>
                  <td className="px-4 py-8 text-sm text-slate-500" colSpan={4}>
                    Recent support activity will appear here after the first incident run.
                  </td>
                </tr>
              ) : null}
            </tbody>
          </table>
          </div>
        </div>
      </section>
    </div>
  );
}
