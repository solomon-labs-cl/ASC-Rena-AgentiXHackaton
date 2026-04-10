import { redirect } from "next/navigation";

type ReportPageProps = {
  searchParams?: Promise<{
    message?: string;
  }>;
};

export default async function ReportPage({ searchParams }: ReportPageProps) {
  const resolvedSearchParams = await searchParams;
  const params = new URLSearchParams({ support: "1" });
  if (resolvedSearchParams?.message) {
    params.set("message", resolvedSearchParams.message);
  }
  redirect(`/store?${params.toString()}`);
}
