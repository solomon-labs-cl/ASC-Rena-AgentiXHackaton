import Link from "next/link";

import { AppShell } from "../components/shell";

const summaryCards = [
  { label: "Open queue", value: "14", detail: "Active incidents" },
  { label: "Auto-routed", value: "82%", detail: "No manual reassignment" },
  { label: "Median triage", value: "4.1s", detail: "From intake to route" },
  { label: "Protected inputs", value: "7", detail: "Sanitized or blocked" }
];

const workspaces = [
  { title: "Commerce", body: "Start from the source system and open support from the shopping flow.", href: "/store?support=1" },
  { title: "Incident Queue", body: "Review routing, ownership, and lifecycle state.", href: "/ops" },
  { title: "Observability", body: "Inspect runtime, retrieval, and validation signals.", href: "/observability" },
  { title: "Governance", body: "Maintain rules, knowledge, and ownership.", href: "/admin" }
];

const quickFlows = [
  {
    title: "Checkout failure",
    body: "Open the support widget with the primary checkout recovery path.",
    href: "/store?support=1&message=My%20email%20is%20alex@luma.test%20and%20order%20ORD-55821%20failed%20at%20checkout%20after%20payment%20was%20approved."
  },
  {
    title: "Promo code issue",
    body: "Open a promotions case with a short path to the queue.",
    href: "/store?support=1&message=My%20email%20is%20alex@luma.test%20and%20order%20ORD-55822%20did%20not%20complete%20because%20the%20promo%20code%20was%20rejected."
  }
];

export default function HomePage() {
  return (
    <AppShell>
      <section className="grid gap-6 lg:grid-cols-[1.15fr_0.85fr]">
        <div className="app-surface overflow-hidden p-10">
          <div className="eyebrow">Operations overview</div>
          <h1 className="mt-3 max-w-3xl text-4xl font-semibold leading-tight text-slate-950 lg:text-[2.75rem]">
            Incident routing with context, control, and traceability.
          </h1>
          <p className="mt-4 max-w-2xl text-base leading-7 text-slate-600">
            Intake, analyze, route, and communicate operational incidents from a single workflow.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link
              className="rounded-full bg-ink px-5 py-3 text-sm font-medium text-white shadow-[0_16px_40px_rgba(15,23,42,0.16)]"
              href={quickFlows[0].href}
            >
              Open checkout recovery
            </Link>
            <Link className="rounded-full border border-line bg-white px-5 py-3 text-sm font-medium" href="/ops">
              Open queue
            </Link>
            <Link className="rounded-full border border-line bg-white px-5 py-3 text-sm font-medium" href="/store">
              Review source system
            </Link>
          </div>
          <div className="mt-10 grid gap-3 sm:grid-cols-3">
            <div className="rounded-2xl bg-slate-50 px-4 py-4">
              <div className="eyebrow">Scope</div>
              <div className="mt-2 text-sm font-medium text-slate-900">Customer systems</div>
            </div>
            <div className="rounded-2xl bg-slate-50 px-4 py-4">
              <div className="eyebrow">Primary workflow</div>
              <div className="mt-2 text-sm font-medium text-slate-900">Analyze, route, communicate</div>
            </div>
            <div className="rounded-2xl bg-slate-50 px-4 py-4">
              <div className="eyebrow">Operating model</div>
              <div className="mt-2 text-sm font-medium text-slate-900">Rules, retrieval, agent reasoning</div>
            </div>
          </div>
        </div>

        <div className="app-surface-muted p-8">
          <div className="eyebrow">Current focus</div>
          <div className="mt-3 text-2xl font-semibold text-slate-950">Payments and customer recovery</div>
          <div className="mt-4 text-sm leading-6 text-slate-600">
            Protect checkout, identity, and order-state flows with explainable routing and visible recovery actions.
          </div>
          <Link
            className="mt-6 inline-flex rounded-full border border-line bg-white px-4 py-2 text-sm font-medium text-slate-900 transition hover:border-slate-400 hover:bg-slate-50"
            href="/ops"
          >
            Open Incident Queue
          </Link>
          <div className="mt-8 space-y-3">
            <div className="rounded-2xl bg-white/80 px-4 py-4">
              <div className="eyebrow">Top destination</div>
              <div className="mt-2 text-sm font-medium text-slate-900">Checkout Operations</div>
            </div>
            <div className="rounded-2xl bg-white/80 px-4 py-4">
              <div className="eyebrow">Most common signal</div>
              <div className="mt-2 text-sm font-medium text-slate-900">Payment submit failure</div>
            </div>
          </div>
        </div>
      </section>

      <section className="mt-8 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {summaryCards.map((card) => (
          <div key={card.label} className="app-surface p-6">
            <div className="eyebrow">{card.label}</div>
            <div className="mt-3 text-3xl font-semibold text-slate-950">{card.value}</div>
            <div className="mt-2 text-sm text-slate-600">{card.detail}</div>
          </div>
        ))}
      </section>

      <section className="mt-8 grid gap-6 lg:grid-cols-[1.05fr_0.95fr]">
        <div className="app-surface p-8">
          <div className="eyebrow">Primary workflow</div>
          <div className="mt-4 grid gap-4 md:grid-cols-4">
            {["Create", "Enrich", "Route", "Communicate"].map((step, index) => (
              <div key={step} className="rounded-2xl bg-slate-50 px-4 py-5">
                <div className="text-xs uppercase tracking-[0.16em] text-slate-500">Step {index + 1}</div>
                <div className="mt-2 text-sm font-medium text-slate-900">{step}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="app-surface p-8">
          <div className="eyebrow">Source system</div>
          <div className="mt-3 text-2xl font-semibold text-slate-950">Luma Home</div>
          <div className="mt-3 text-sm leading-6 text-slate-600">
            Customer-facing commerce signals flow into the incident workspace with evidence, routing, and customer updates.
          </div>
        </div>
      </section>

      <section className="mt-8 grid gap-4 lg:grid-cols-2">
        {quickFlows.map((flow) => (
          <Link key={flow.title} href={flow.href} className="app-surface-muted p-6 transition hover:-translate-y-0.5">
            <div className="eyebrow">{flow.title === "Checkout failure" ? "Featured issue" : "Suggested flow"}</div>
            <div className="mt-2 text-lg font-semibold text-slate-950">{flow.title}</div>
            <p className="mt-2 text-sm leading-6 text-slate-600">{flow.body}</p>
          </Link>
        ))}
      </section>

      <section className="mt-8 grid gap-6 md:grid-cols-2 xl:grid-cols-4">
        {workspaces.map((workspace) => (
          <Link key={workspace.title} href={workspace.href} className="app-surface p-6 transition hover:-translate-y-0.5">
            <div className="text-lg font-semibold text-slate-950">{workspace.title}</div>
            <p className="mt-2 text-sm leading-6 text-slate-600">{workspace.body}</p>
          </Link>
        ))}
      </section>
    </AppShell>
  );
}
