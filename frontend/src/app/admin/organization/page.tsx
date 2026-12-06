"use client";

import { useQuery } from "@tanstack/react-query";
import { AppShell } from "@/components/AppShell";
import { Card, ErrorState, LoadingState } from "@/components/ui";
import { apiRequest, ApiError } from "@/lib/api-client";

interface Organization {
  id: string;
  name: string;
  slug: string;
  plan: string;
  is_demo: boolean;
}

export default function OrganizationPage() {
  const { data, isLoading, error } = useQuery<Organization, ApiError>({
    queryKey: ["organization"],
    queryFn: () => apiRequest<Organization>("/organizations/current"),
  });

  return (
    <AppShell title="Organization">
      {isLoading && <LoadingState />}
      {error && <ErrorState message={error.message} />}
      {data && (
        <Card className="max-w-md">
          <dl className="space-y-2 text-sm">
            <Row label="Name" value={data.name} />
            <Row label="Slug" value={data.slug} />
            <Row label="Plan" value={data.plan} />
            <Row label="Demo organization" value={data.is_demo ? "Yes" : "No"} />
          </dl>
        </Card>
      )}
    </AppShell>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between border-b border-surface-border py-2 last:border-0">
      <dt className="text-ink-muted">{label}</dt>
      <dd className="text-ink-primary">{value}</dd>
    </div>
  );
}
