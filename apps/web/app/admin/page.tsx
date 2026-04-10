import { AppShell } from "../../components/shell";
import { AdminPanel } from "./admin-panel";

export default function AdminPage() {
  return (
    <AppShell>
      <div className="ops-surface">
        <AdminPanel />
      </div>
    </AppShell>
  );
}
