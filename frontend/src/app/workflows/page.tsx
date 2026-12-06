"use client";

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
      {isLoading && <LoadingState />}
      {error && <ErrorState message={error.message} />}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {data?.map((wf) => (
          <Card key={wf.id}>
            <div className="flex items-center justify-between">
              <div className="font-medium text-ink-primary">{wf.name}</div>
              <Badge tone={wf.status === "active" ? "success" : "neutral"}>{wf.status}</Badge>
            </div>
          </Card>
        ))}
        {data?.length === 0 && (
          <div className="text-sm text-ink-muted">
            No workflows yet. Implemented step types: trigger, condition, transform, approval, notification,
            output — see SYSTEM_ARCHITECTURE.md §7.
          </div>
        )}
      </div>
    </AppShell>
  );
}
