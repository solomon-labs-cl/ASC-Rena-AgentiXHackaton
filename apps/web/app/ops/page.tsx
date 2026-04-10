import { AppShell } from "../../components/shell";
import { TicketPanel } from "./ticket-panel";

type OpsPageProps = {
  searchParams?: Promise<{ ticketId?: string; modal?: string }>;
};

export default async function OpsPage({ searchParams }: OpsPageProps) {
  const resolvedSearchParams = await searchParams;

  return (
    <AppShell>
      <div className="ops-surface">
        <TicketPanel ticketId={resolvedSearchParams?.ticketId} modalView={resolvedSearchParams?.modal === "1"} />
      </div>
    </AppShell>
  );
}
