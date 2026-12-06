"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { AppShell } from "@/components/AppShell";
import { Badge, Card, ErrorState, LoadingState } from "@/components/ui";
import { apiRequest, ApiError } from "@/lib/api-client";

interface WorkflowItem {
  id: string;
  name: string;
  status: string;
}

export default function WorkflowsPage() {
  const { data, isLoading, error } = useQuery<WorkflowItem[], ApiError>({
    queryKey: ["workflows"],
    queryFn: () => apiRequest<WorkflowItem[]>("/workflows"),
  });

  return (
    <AppShell title="Workflow Automation">
      <div className="mb-4 flex items-center justify-between">
        <p className="text-xs text-ink-muted max-w-xl">
          Implemented step types: trigger, condition, transform, approval, notification, output — any other node
          type is shown as "not executable" rather than claimed functional. See SYSTEM_ARCHITECTURE.md §7.
        </p>
        <Link href="/workflows/new" className="shrink-0 rounded-md bg-accent-blue px-4 py-2 text-sm font-medium text-white">
          New workflow
        </Link>
      </div>

      {isLoading && <LoadingState />}
      {error && <ErrorState message={error.message} />}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {data?.map((wf) => (
          <Link key={wf.id} href={`/workflows/${wf.id}`}>
            <Card className="transition hover:border-accent-blue">
              <div className="flex items-center justify-between">
                <div className="font-medium text-ink-primary">{wf.name}</div>
                <Badge tone={wf.status === "active" ? "success" : "neutral"}>{wf.status}</Badge>
              </div>
            </Card>
          </Link>
        ))}
        {data?.length === 0 && <div className="text-sm text-ink-muted">No workflows yet — create one to get started.</div>}
      </div>
    </AppShell>
  );
}
