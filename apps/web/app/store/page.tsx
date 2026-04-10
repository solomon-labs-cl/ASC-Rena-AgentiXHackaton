import { AppShell } from "../../components/shell";
import { CommerceExperience } from "./storefront";

type StorePageProps = {
  searchParams?: Promise<{
    support?: string;
    message?: string;
  }>;
};

export default async function StorePage({ searchParams }: StorePageProps) {
  const resolvedSearchParams = await searchParams;

  return (
    <AppShell>
      <CommerceExperience
        initialMessage={resolvedSearchParams?.message}
        initialSupportOpen={resolvedSearchParams?.support === "1"}
      />
    </AppShell>
  );
}
