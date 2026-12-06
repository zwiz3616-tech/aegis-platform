"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AppShell } from "@/components/AppShell";
import { Badge, Card, ErrorState, LoadingState } from "@/components/ui";
import { apiRequest, ApiError } from "@/lib/api-client";

interface Integration {
  id: string;
  name: string;
  provider: string;
  status: string;
}

export default function IntegrationsPage() {
  const queryClient = useQueryClient();
  const { data, isLoading, error } = useQuery<Integration[], ApiError>({
    queryKey: ["integrations"],
    queryFn: () => apiRequest<Integration[]>("/integrations"),
  });

  async function test(id: string) {
    await apiRequest(`/integrations/${id}/test`, { method: "POST" });
    queryClient.invalidateQueries({ queryKey: ["integrations"] });
  }

  const toneFor = (status: string) => (status === "connected" ? "success" : status === "error" ? "danger" : "neutral");

  return (
    <AppShell title="Integrations">
      {isLoading && <LoadingState />}
      {error && <ErrorState message={error.message} />}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {data?.map((i) => (
          <Card key={i.id}>
            <div className="flex items-center justify-between">
              <div>
                <div className="font-medium text-ink-primary">{i.name}</div>
                <div className="text-xs text-ink-secondary">{i.provider}</div>
              </div>
              <Badge tone={toneFor(i.status)}>{i.status.replace("_", " ")}</Badge>
            </div>
            <button
              onClick={() => test(i.id)}
              className="mt-3 rounded-md border border-surface-border px-3 py-1.5 text-xs text-ink-secondary hover:text-ink-primary"
            >
              Test connection
            </button>
          </Card>
        ))}
        {data?.length === 0 && (
          <div className="text-sm text-ink-muted">
            No integrations configured yet — connections only show "connected" once real credentials/endpoints
            are set up. See MODULE 15 in PRODUCT_REQUIREMENTS.md.
          </div>
        )}
      </div>
    </AppShell>
  );
}
