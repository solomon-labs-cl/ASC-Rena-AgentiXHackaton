import { AppShell } from "../../components/shell";
import { ObservabilityPanel } from "./panel";

export default function ObservabilityPage() {
  return (
    <AppShell>
      <div className="ops-surface">
        <ObservabilityPanel />
      </div>
    </AppShell>
  );
}
