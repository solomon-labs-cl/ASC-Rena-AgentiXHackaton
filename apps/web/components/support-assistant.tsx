"use client";

import { useEffect, useMemo, useRef, useState } from "react";

import { sendSupportChat, type SupportChatResult, type SupportShortcut } from "../lib/api";

type ChatMessage = {
  id: string;
  role: "assistant" | "user";
  content: string;
  meta?: SupportChatResult | null;
};

type ShortcutChip = {
  label: string;
  shortcut: SupportShortcut;
  message: string;
};

type SupportAssistantProps = {
  initialMessage?: string;
  compact?: boolean;
};

const chips: ShortcutChip[] = [
  { label: "Checkout", shortcut: "checkout_failed", message: "I need help with checkout." },
  { label: "Order", shortcut: "order_issue", message: "I need help with an order." },
  { label: "Catalog", shortcut: "catalog_issue", message: "I found a broken product page." },
  { label: "Status", shortcut: "track_issue", message: "I want to check an existing issue." }
];

const loadingMessages = [
  "Thinking...",
  "Working...",
  "Checking...",
  "Reviewing..."
];

const MIN_PENDING_MS = 1100;
const welcomeMessage: ChatMessage = {
  id: "assistant-welcome",
  role: "assistant",
  content: "Hi, I'm ASC. Tell me what happened and I’ll take it from there."
};

function issueReferenceFromText(value: string) {
  const match = value.match(/\b(?:ISS|OPS|INC)-[A-Z0-9]+\b/i);
  return match ? match[0].toUpperCase() : "";
}

function inferEvidenceType(file: File | null): "image" | "log" | undefined {
  if (!file) {
    return undefined;
  }

  if (file.type.startsWith("image/")) {
    return "image";
  }

  return "log";
}

export function SupportAssistant({ initialMessage, compact = false }: SupportAssistantProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([welcomeMessage]);
  const [draft, setDraft] = useState("");
  const [attachment, setAttachment] = useState<File | null>(null);
  const [pending, setPending] = useState(false);
  const [pendingMessage, setPendingMessage] = useState(loadingMessages[0]);
  const [error, setError] = useState("");
  const transcriptEndRef = useRef<HTMLDivElement | null>(null);

  const latestIssue = useMemo(() => {
    const reversed = [...messages].reverse();
    return reversed.find((message) => message.meta?.issue_key)?.meta ?? null;
  }, [messages]);

  useEffect(() => {
    if (initialMessage) {
      setDraft(initialMessage);
    }
  }, [initialMessage]);

  useEffect(() => {
    if (!pending) {
      setPendingMessage(loadingMessages[0]);
      return;
    }
    const currentIndex = Math.floor(Math.random() * loadingMessages.length);
    setPendingMessage(loadingMessages[currentIndex]);
  }, [pending]);

  useEffect(() => {
    const frame = window.requestAnimationFrame(() => {
      transcriptEndRef.current?.scrollIntoView({ block: "end" });
    });
    return () => window.cancelAnimationFrame(frame);
  }, [messages, pending]);

  async function submitMessage(message: string, shortcut?: SupportShortcut) {
    const trimmed = message.trim();
    if (!trimmed || pending) {
      return;
    }

    const userMessage: ChatMessage = {
      id: `user-${crypto.randomUUID()}`,
      role: "user",
      content: trimmed
    };
    const nextHistory = messages.slice(-8).map((entry) => ({
      role: entry.role,
      content: entry.content
    }));

    setMessages((current) => [...current, userMessage]);
    setDraft("");
    setPending(true);
    setError("");
    const startedAt = performance.now();

    try {
      const result = await sendSupportChat({
        message: trimmed,
        shortcut,
        issue_reference: issueReferenceFromText(trimmed) || latestIssue?.issue_key || undefined,
        evidence_type: inferEvidenceType(attachment),
        evidence_file: attachment,
        history: nextHistory
      });

      const elapsed = performance.now() - startedAt;
      const remaining = Math.max(0, MIN_PENDING_MS - elapsed);
      if (remaining > 0) {
        await new Promise((resolve) => window.setTimeout(resolve, remaining));
      }

      setMessages((current) => [
        ...current,
        {
          id: `assistant-${crypto.randomUUID()}`,
          role: "assistant",
          content: result.message,
          meta: result
        }
      ]);
      setAttachment(null);
    } catch (submitError) {
      const fallbackMessage = submitError instanceof Error ? submitError.message : "Support is unavailable right now.";
      setError(fallbackMessage);
      setMessages((current) => [
        ...current,
        {
          id: `assistant-error-${crypto.randomUUID()}`,
          role: "assistant",
          content: "I could not finish that request. Please try again in a moment."
        }
      ]);
    } finally {
      setPending(false);
    }
  }

  async function onChipClick(chip: ShortcutChip) {
    const message = chip.shortcut === "create_issue" && draft.trim() ? draft.trim() : chip.message;
    await submitMessage(message, chip.shortcut);
  }

  return (
    <div
      className={`flex h-full min-h-0 overflow-hidden flex-col ${
        compact ? "overflow-hidden" : "rounded-[1.75rem] border border-line bg-white p-4 sm:p-5"
      }`}
    >
      {!compact ? (
        <div className="flex items-start justify-between gap-4">
          <div>
            <div className="text-xs uppercase tracking-[0.22em] text-slate-500">Support assistant</div>
            <h2 className="mt-2 text-xl font-semibold text-slate-950">Message ASC</h2>
          </div>
          {latestIssue?.issue_key ? (
            <div className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700">
              {latestIssue.issue_key}
            </div>
          ) : null}
        </div>
      ) : latestIssue?.issue_key ? (
        <div className="mb-4 flex justify-end">
          <div className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700">
            {latestIssue.issue_key}
          </div>
        </div>
      ) : null}

      <div className={`flex min-h-0 flex-1 overflow-hidden flex-col ${compact ? "" : "rounded-[1.5rem] bg-[#f6f8fb] p-3"}`}>
        <div
          className={`min-h-0 flex-1 overflow-hidden ${compact ? "rounded-[1.5rem] bg-[#f6f8fb] p-3" : ""}`}
        >
          <div className="h-full min-h-0 space-y-3 overflow-y-auto overscroll-contain pr-1">
            {messages.map((message) => (
              <div key={message.id} className={`flex ${message.role === "assistant" ? "justify-start" : "justify-end"}`}>
                <div
                  className={`inline-flex max-w-[85%] flex-col rounded-[1.25rem] px-4 py-3 text-sm leading-6 ${
                    message.role === "assistant"
                      ? "bg-white text-slate-700 shadow-[0_12px_30px_rgba(15,23,42,0.04)]"
                      : "bg-slate-950 text-white"
                  }`}
                >
                  <div className="break-words">{message.content}</div>
                  {message.meta?.issue_key ? (
                    <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-slate-200/80 pt-3 text-xs text-slate-500">
                      <span className="rounded-full bg-slate-100 px-2.5 py-1 font-medium text-slate-700">
                        {message.meta.issue_key}
                      </span>
                      {message.meta.issue_status ? (
                        <span className="rounded-full bg-slate-100 px-2.5 py-1 font-medium text-slate-700">
                          {message.meta.issue_status}
                        </span>
                      ) : null}
                      {message.meta.owner_team ? <span>Assigned to {message.meta.owner_team}.</span> : null}
                    </div>
                  ) : null}
                </div>
              </div>
            ))}

            {pending ? (
              <div className="flex justify-start">
                <div className="inline-flex max-w-[85%] flex-col rounded-[1.25rem] bg-white px-4 py-3 text-sm text-slate-500 shadow-[0_12px_30px_rgba(15,23,42,0.04)]">
                  <div className="wave-text">
                    {pendingMessage.split("").map((character, index) => (
                      <span
                        key={`${character}-${index}`}
                        className="wave-char"
                        style={{ animationDelay: `${index * 0.03}s` }}
                      >
                        {character === " " ? "\u00A0" : character}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            ) : null}
            <div ref={transcriptEndRef} />
          </div>
        </div>
      </div>

      <div className="mt-3 flex shrink-0 flex-wrap gap-2">
        {chips.map((chip) => (
          <button
            key={chip.label}
            className="ui-button-secondary min-h-8 px-3 py-1.5 text-xs"
            disabled={pending}
            onClick={() => void onChipClick(chip)}
            type="button"
          >
            {chip.label}
          </button>
        ))}
      </div>

      <div className={`mt-3 shrink-0 ${compact ? "rounded-[1.5rem] border border-line bg-white p-3" : "rounded-[1.5rem] border border-line p-3"}`}>
        <div className="flex items-center gap-2 rounded-[1.1rem] bg-slate-50 px-3 py-2">
          <label className="flex h-11 w-11 cursor-pointer items-center justify-center rounded-full text-slate-500 transition hover:bg-white hover:text-slate-800">
            <svg aria-hidden="true" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24">
              <path
                d="m18.375 12.74-6.97 6.97a4.125 4.125 0 1 1-5.833-5.834l8.97-8.97a2.75 2.75 0 1 1 3.89 3.89l-8.975 8.975a1.375 1.375 0 1 1-1.944-1.944l7.56-7.56"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
            <input
              accept=".png,.jpg,.jpeg,.webp,.txt,.log,.json"
              className="hidden"
              onChange={(event) => setAttachment(event.target.files?.[0] ?? null)}
              type="file"
            />
          </label>
          <input
            className="h-11 w-full bg-transparent px-1 text-sm outline-none"
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                void submitMessage(draft);
              }
            }}
            placeholder="Describe the issue or ask about an existing one."
            value={draft}
          />
          <button
            aria-label="Send message"
            className="ui-button-primary h-11 w-11 rounded-full px-0"
            disabled={pending || !draft.trim()}
            onClick={() => void submitMessage(draft)}
            type="button"
          >
            <svg aria-hidden="true" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
              <path d="M5 12h14M13 5l7 7-7 7" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </button>
        </div>
        {attachment ? <div className="mt-2 text-xs text-slate-500">Attached: {attachment.name}</div> : null}
      </div>

      {error ? <div className="text-sm text-rose-600">{error}</div> : null}
    </div>
  );
}
