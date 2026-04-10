export type IncidentPayload = {
  title?: string;
  description: string;
  affected_service?: string;
  affected_area: "Checkout" | "Cart" | "Catalog" | "Auth" | "Orders" | "Promotions" | "Media";
  reported_severity?: "Low" | "Medium" | "High" | "Critical";
  source?: string;
  environment?: string;
  notes?: string;
  evidence_type: "image" | "log";
  evidence_file: File;
  reporter_email?: string;
};

export type SupportShortcut =
  | "checkout_failed"
  | "order_issue"
  | "catalog_issue"
  | "track_issue"
  | "create_issue";

export type SupportChatPayload = {
  message: string;
  shortcut?: SupportShortcut;
  reporter_email?: string;
  issue_reference?: string;
  evidence_type?: "image" | "log";
  evidence_file?: File | null;
  history?: Array<{ role: "assistant" | "user"; content: string }>;
};

export type SupportChatResult = {
  action: "issue_created" | "status_shared" | "clarification" | "message";
  message: string;
  issue_key: string | null;
  incident_id: string | null;
  ticket_id: string | null;
  issue_status: string | null;
  title: string | null;
  severity: string | null;
  owner_team: string | null;
  created_at: string | null;
  related_tags: string[];
};

export type TicketStatus = "Open" | "Triaged" | "In Progress" | "Resolved";
export type TicketSeverity = "Low" | "Medium" | "High" | "Critical";
export type TicketCommunicationChannel = "slack" | "email";

export type IncidentResult = {
  incident_id: string;
  ticket_id: string;
  title: string;
  status: "received" | "triaged";
  severity: string;
  owner_team: string;
  confidence: number;
  summary: string;
  probable_cause: string;
  suggested_next_step: string;
  suggested_runbook: string;
  dispatch_status: string;
  evidence_summary: string;
  extracted_signals: string[];
  prompt_injection_suspected: boolean;
  context_sources: string[];
  similar_incidents: string[];
  applied_rules: string[];
  created_at: string;
};

export type TicketEvent = {
  type:
    | "reported"
    | "triaged"
    | "dispatched"
    | "status_changed"
    | "resolved"
    | "reopened"
    | "reporter_notified"
    | "note_added"
    | "team_notified"
    | "customer_emailed";
  message: string;
  created_at: string;
};

export type ReporterUpdateRecord = {
  incident_id: string;
  ticket_id: string;
  ticket_title: string;
  ticket_status: string;
  channel: string;
  recipient: string | null;
  subject: string;
  message: string;
  created_at: string;
};

export type RuleRecord = {
  rule_id: string;
  kind: string;
  enabled: boolean;
  priority: number;
  when: Record<string, unknown>;
  then: Record<string, unknown>;
};

export type SupportPresetRecord = {
  preset_id: string;
  name: string;
  description: string;
  base_system_prompt: string;
};

export type SupportAssistantProfileRecord = {
  active_preset_id: string;
  tone: string;
  response_length: string;
  extra_instructions: string;
  base_system_prompt_override: string;
  resolved_system_prompt: string;
  presets: SupportPresetRecord[];
};

export type SupportAssistantProfileUpdate = {
  active_preset_id: string;
  tone: string;
  response_length: string;
  extra_instructions: string;
  base_system_prompt_override: string;
};

export type SupportContextDocumentRecord = {
  document_id: string;
  title: string;
  file_name: string;
  file_type: string;
  size_bytes: number;
  uploaded_at: string;
  snippet: string;
  tags: string[];
};

export type AdminIncidentRecord = {
  incident_id: string;
  ticket_id: string;
  affected_area: string;
  status: string;
  severity: string;
  owner_team: string;
  confidence: number;
  created_at: string;
};

export type OwnershipRecord = {
  team_name: string;
  domains: string[];
};

export type ExecutionRecord = {
  incident_id: string;
  ticket_id: string | null;
  event_type: string;
  summary: string;
  created_at: string;
};

export type KnowledgeSourceRecord = {
  source_id: string;
  title: string;
  source_type: string;
  domain: string | null;
  owner_team: string | null;
  snippet: string;
  path: string;
};

export type KnowledgeOverview = {
  collection_name: string;
  backend: string;
  status: string;
  total_documents: number;
  total_chunks: number;
  last_indexed_at: string | null;
  last_error: string | null;
  sources: KnowledgeSourceRecord[];
};

export type ObservabilitySummary = {
  total_runs: number;
  llm_backed_runs: number;
  qdrant_backed_runs: number;
  median_duration_ms: number;
  average_duration_ms: number;
  average_retrieval_hits: number;
  average_estimated_cost_usd: number;
  total_estimated_cost_usd: number;
  total_tokens: number;
  last_recorded_at: string | null;
};

export type ObservabilityRunRecord = {
  incident_id: string;
  ticket_id: string | null;
  ticket_title: string | null;
  issue_summary: string | null;
  trace_id: string;
  status: string;
  retrieval_backend: string;
  retrieval_hits: number;
  llm_requests: number;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  estimated_cost_usd: number;
  total_duration_ms: number;
  stage_timings: Record<string, number>;
  llm_usage: Array<Record<string, string | number | boolean>>;
  safety_summary: {
    suspicious_input: boolean;
    redaction_count: number;
    validation_passed: boolean;
    corrected_fields: number;
  };
  processing_summary: {
    normalized_intake_generated: boolean;
    evidence_extraction_validated: boolean;
    structured_triage_persisted: boolean;
  };
  top_context_sources: string[];
  created_at: string;
};

export type DemoScenarioRecord = {
  scenario_id: string;
  title: string;
  tagline: string;
  affected_area: string;
  evidence_type: "image" | "log";
  evidence_filename: string;
  recommended: boolean;
  expected_owner_team: string;
  expected_flow: string;
};

export type DemoSeedResponse = {
  seeded_count: number;
  incidents: IncidentResult[];
};

export type TicketRecord = {
  ticket_id: string;
  incident_id: string;
  title: string;
  status: TicketStatus;
  severity: TicketSeverity;
  domain: string;
  affected_service: string | null;
  environment: string | null;
  source: string | null;
  reported_severity: string | null;
  reporter_notes: string | null;
  owner_team: string;
  confidence: number;
  summary: string;
  probable_cause: string;
  suggested_next_step: string;
  suggested_runbook: string;
  dispatch_status: string;
  evidence_summary: string;
  extracted_signals: string[];
  prompt_injection_suspected: boolean;
  guardrails: {
    suspicious_input: boolean;
    redaction_labels: string[];
    suspicious_patterns: string[];
    input_modified: boolean;
    evidence_modified: boolean;
    output_validated: boolean;
    corrected_fields: string[];
  };
  structured_processing: {
    normalized_intake_generated: boolean;
    evidence_extraction_validated: boolean;
    schema_validation_passed: boolean;
    triage_decision_persisted: boolean;
    validation_notes: string[];
  };
  context_sources: string[];
  similar_incidents: string[];
  applied_rules: string[];
  dispatch: {
    destination_team: string;
    channel: string;
    status: string;
    created_at: string | null;
    preview: string;
  };
  evidence_type: "image" | "log";
  evidence_filename: string;
  reporter_email: string | null;
  reporter_updates: ReporterUpdateRecord[];
  created_at: string;
  events: TicketEvent[];
};

export type TicketFilters = {
  status?: TicketStatus | "";
  severity?: TicketSeverity | "";
  owner_team?: string;
  domain?: string;
  search?: string;
};

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export async function sendSupportChat(payload: SupportChatPayload): Promise<SupportChatResult> {
  const body = new FormData();
  body.set("message", payload.message);
  if (payload.shortcut) {
    body.set("shortcut", payload.shortcut);
  }
  if (payload.reporter_email) {
    body.set("reporter_email", payload.reporter_email);
  }
  if (payload.issue_reference) {
    body.set("issue_reference", payload.issue_reference);
  }
  if (payload.evidence_type) {
    body.set("evidence_type", payload.evidence_type);
  }
  if (payload.evidence_file) {
    body.set("evidence_file", payload.evidence_file);
  }
  if (payload.history?.length) {
    body.set("history_json", JSON.stringify(payload.history));
  }

  const response = await fetch(`${API_URL}/api/support/chat`, {
    method: "POST",
    body
  });

  if (!response.ok) {
    let detail = "Failed to contact support.";
    try {
      const errorBody = (await response.json()) as { detail?: string };
      if (errorBody.detail) {
        detail = errorBody.detail;
      }
    } catch {
      // Keep fallback detail.
    }
    throw new Error(detail);
  }

  return response.json();
}

export function ticketConversationTranscriptUrl(ticketId: string): string {
  return `${API_URL}/api/tickets/${encodeURIComponent(ticketId)}/conversation.txt`;
}

export async function createIncident(payload: IncidentPayload): Promise<IncidentResult> {
  const body = new FormData();
  if (payload.title) {
    body.set("title", payload.title);
  }
  body.set("description", payload.description);
  if (payload.affected_service) {
    body.set("affected_service", payload.affected_service);
  }
  body.set("affected_area", payload.affected_area);
  if (payload.reported_severity) {
    body.set("reported_severity", payload.reported_severity);
  }
  if (payload.source) {
    body.set("source", payload.source);
  }
  if (payload.environment) {
    body.set("environment", payload.environment);
  }
  if (payload.notes) {
    body.set("notes", payload.notes);
  }
  body.set("evidence_type", payload.evidence_type);
  if (payload.reporter_email) {
    body.set("reporter_email", payload.reporter_email);
  }
  body.set("evidence_file", payload.evidence_file);

  const response = await fetch(`${API_URL}/api/incidents`, {
    method: "POST",
    body
  });

  if (!response.ok) {
    let detail = "Failed to submit incident.";
    try {
      const errorBody = (await response.json()) as { detail?: string };
      if (errorBody.detail) {
        detail = errorBody.detail;
      }
    } catch {
      // Keep the fallback error.
    }
    throw new Error(detail);
  }

  return response.json();
}

export async function listTickets(filters: TicketFilters = {}): Promise<TicketRecord[]> {
  const searchParams = new URLSearchParams();
  if (filters.status) {
    searchParams.set("status", filters.status);
  }
  if (filters.severity) {
    searchParams.set("severity", filters.severity);
  }
  if (filters.owner_team) {
    searchParams.set("owner_team", filters.owner_team);
  }
  if (filters.domain) {
    searchParams.set("domain", filters.domain);
  }
  if (filters.search) {
    searchParams.set("search", filters.search);
  }

  const query = searchParams.toString();
  const response = await fetch(`${API_URL}/api/tickets${query ? `?${query}` : ""}`, { cache: "no-store" });

  if (!response.ok) {
    throw new Error("Failed to load tickets.");
  }

  return response.json();
}

export async function getTicket(ticketId: string): Promise<TicketRecord> {
  const response = await fetch(`${API_URL}/api/tickets/${ticketId}`, { cache: "no-store" });

  if (!response.ok) {
    throw new Error("Failed to load ticket.");
  }

  return response.json();
}

export async function listReporterUpdates(filters: {
  incident_id?: string;
  ticket_id?: string;
  reporter_email?: string;
} = {}): Promise<ReporterUpdateRecord[]> {
  const searchParams = new URLSearchParams();
  if (filters.incident_id) {
    searchParams.set("incident_id", filters.incident_id);
  }
  if (filters.ticket_id) {
    searchParams.set("ticket_id", filters.ticket_id);
  }
  if (filters.reporter_email) {
    searchParams.set("reporter_email", filters.reporter_email);
  }

  const query = searchParams.toString();
  const response = await fetch(`${API_URL}/api/reporter-updates${query ? `?${query}` : ""}`, { cache: "no-store" });

  if (!response.ok) {
    throw new Error("Failed to load reporter updates.");
  }

  return response.json();
}

export async function updateTicketStatus(
  ticketId: string,
  status: TicketStatus,
  note?: string
): Promise<TicketRecord> {
  const response = await fetch(`${API_URL}/api/tickets/${ticketId}/status`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ status, note })
  });

  if (!response.ok) {
    throw new Error("Failed to update ticket status.");
  }

  return response.json();
}

export async function addTicketNote(ticketId: string, note: string): Promise<TicketRecord> {
  const response = await fetch(`${API_URL}/api/tickets/${ticketId}/notes`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ note })
  });

  if (!response.ok) {
    throw new Error("Failed to add ticket note.");
  }

  return response.json();
}

export async function sendTicketCommunication(
  ticketId: string,
  payload: { channel: TicketCommunicationChannel; recipient?: string; subject?: string; message: string }
): Promise<TicketRecord> {
  const response = await fetch(`${API_URL}/api/tickets/${ticketId}/communications`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });

  if (!response.ok) {
    let detail = "Failed to send communication.";
    try {
      const errorBody = (await response.json()) as { detail?: string };
      if (errorBody.detail) {
        detail = errorBody.detail;
      }
    } catch {
      // Keep fallback detail.
    }
    throw new Error(detail);
  }

  return response.json();
}

export async function listRules(): Promise<RuleRecord[]> {
  const response = await fetch(`${API_URL}/api/admin/rules`, { cache: "no-store" });

  if (!response.ok) {
    throw new Error("Failed to load rules.");
  }

  return response.json();
}

export async function listAdminIncidents(): Promise<AdminIncidentRecord[]> {
  const response = await fetch(`${API_URL}/api/admin/incidents`, { cache: "no-store" });

  if (!response.ok) {
    throw new Error("Failed to load admin incidents.");
  }

  return response.json();
}

export async function updateRule(ruleId: string, payload: Pick<RuleRecord, "enabled" | "priority" | "when" | "then">): Promise<RuleRecord> {
  const response = await fetch(`${API_URL}/api/admin/rules/${ruleId}`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });

  if (!response.ok) {
    throw new Error("Failed to update rule.");
  }

  return response.json();
}

export async function listOwnership(): Promise<OwnershipRecord[]> {
  const response = await fetch(`${API_URL}/api/admin/ownership`, { cache: "no-store" });

  if (!response.ok) {
    throw new Error("Failed to load ownership.");
  }

  return response.json();
}

export async function listExecutions(limit = 20): Promise<ExecutionRecord[]> {
  const response = await fetch(`${API_URL}/api/admin/executions?limit=${limit}`, { cache: "no-store" });

  if (!response.ok) {
    throw new Error("Failed to load execution records.");
  }

  return response.json();
}

export async function getKnowledgeOverview(): Promise<KnowledgeOverview> {
  const response = await fetch(`${API_URL}/api/admin/knowledge`, { cache: "no-store" });

  if (!response.ok) {
    throw new Error("Failed to load knowledge sources.");
  }

  return response.json();
}

export async function reindexKnowledge(): Promise<KnowledgeOverview> {
  const response = await fetch(`${API_URL}/api/admin/knowledge/reindex`, {
    method: "POST"
  });

  if (!response.ok) {
    throw new Error("Failed to reindex knowledge.");
  }

  return response.json();
}

export async function getSupportAssistantProfile(): Promise<SupportAssistantProfileRecord> {
  const response = await fetch(`${API_URL}/api/admin/support-profile`, { cache: "no-store" });

  if (!response.ok) {
    throw new Error("Failed to load support assistant settings.");
  }

  return response.json();
}

export async function updateSupportAssistantProfile(
  payload: SupportAssistantProfileUpdate
): Promise<SupportAssistantProfileRecord> {
  const response = await fetch(`${API_URL}/api/admin/support-profile`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });

  if (!response.ok) {
    throw new Error("Failed to update support assistant settings.");
  }

  return response.json();
}

export async function listSupportContextDocuments(): Promise<SupportContextDocumentRecord[]> {
  const response = await fetch(`${API_URL}/api/admin/support-context`, { cache: "no-store" });

  if (!response.ok) {
    throw new Error("Failed to load support context.");
  }

  return response.json();
}

export async function uploadSupportContextDocument(file: File): Promise<SupportContextDocumentRecord> {
  const body = new FormData();
  body.set("file", file);

  const response = await fetch(`${API_URL}/api/admin/support-context`, {
    method: "POST",
    body
  });

  if (!response.ok) {
    let detail = "Failed to upload support context.";
    try {
      const errorBody = (await response.json()) as { detail?: string };
      if (errorBody.detail) {
        detail = errorBody.detail;
      }
    } catch {
      // Keep fallback detail.
    }
    throw new Error(detail);
  }

  return response.json();
}

export async function getObservabilitySummary(): Promise<ObservabilitySummary> {
  const response = await fetch(`${API_URL}/api/observability/summary`, { cache: "no-store" });

  if (!response.ok) {
    throw new Error("Failed to load observability summary.");
  }

  return response.json();
}

export async function listObservabilityRuns(limit = 20): Promise<ObservabilityRunRecord[]> {
  const response = await fetch(`${API_URL}/api/observability/runs?limit=${limit}`, { cache: "no-store" });

  if (!response.ok) {
    throw new Error("Failed to load observability runs.");
  }

  return response.json();
}

export async function listDemoScenarios(): Promise<DemoScenarioRecord[]> {
  const response = await fetch(`${API_URL}/api/demo/scenarios`, { cache: "no-store" });

  if (!response.ok) {
    throw new Error("Failed to load incident templates.");
  }

  return response.json();
}

export async function runDemoScenario(scenarioId: string): Promise<IncidentResult> {
  const response = await fetch(`${API_URL}/api/demo/scenarios/${scenarioId}/run`, {
    method: "POST"
  });

  if (!response.ok) {
    throw new Error("Failed to run incident template.");
  }

  return response.json();
}

export async function seedDemoScenarios(): Promise<DemoSeedResponse> {
  const response = await fetch(`${API_URL}/api/demo/seed`, {
    method: "POST"
  });

  if (!response.ok) {
    throw new Error("Failed to load incident templates.");
  }

  return response.json();
}
