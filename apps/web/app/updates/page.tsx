import { AppShell } from "../../components/shell";
import { UpdatesPanel } from "./updates-panel";

type UpdatesPageProps = {
  searchParams?: Promise<{
    incidentId?: string;
    ticketId?: string;
    reporterEmail?: string;
  }>;
};

export default async function UpdatesPage({ searchParams }: UpdatesPageProps) {
  const resolvedSearchParams = await searchParams;

  return (
    <AppShell>
      <div className="ops-surface mx-auto max-w-5xl">
        <div className="rounded-3xl border border-[#d6e3fb] bg-[rgba(248,251,255,0.86)] p-8 backdrop-blur">
        <div className="text-xs uppercase tracking-[0.22em] text-slate-500">Customer Updates</div>
        <h1 className="mt-2 text-3xl font-semibold">Resolution updates</h1>
        <div className="mt-8">
          <UpdatesPanel
            incidentId={resolvedSearchParams?.incidentId}
            ticketId={resolvedSearchParams?.ticketId}
            reporterEmail={resolvedSearchParams?.reporterEmail}
          />
        </div>
        </div>
      </div>
    </AppShell>
  );
}
