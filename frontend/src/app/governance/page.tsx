"use client";

import { useQuery } from "@tanstack/react-query";
import { AppShell } from "@/components/AppShell";
import { Card, ErrorState, LoadingState, StatCard, Table } from "@/components/ui";
import { apiRequest, ApiError } from "@/lib/api-client";

interface UsageSummary {
  group: string;
  request_count: number;
  total_input_tokens: number;
  total_output_tokens: number;
  total_estimated_cost_usd: number | null;
}
interface AuditEvent {
  id: string;
  action: string;
  target_type: string;
  target_id: string;
  created_at: string;
}

export default function GovernancePage() {
  const usage = useQuery<UsageSummary[], ApiError>({
    queryKey: ["usage"],
    queryFn: () => apiRequest<UsageSummary[]>("/governance/usage?group_by=model"),
  });
  const audit = useQuery<AuditEvent[], ApiError>({
    queryKey: ["audit"],
    queryFn: () => apiRequest<AuditEvent[]>("/governance/audit-events"),
  });

  const totalCost = usage.data?.reduce((sum, u) => sum + (u.total_estimated_cost_usd ?? 0), 0) ?? 0;
  const totalRequests = usage.data?.reduce((sum, u) => sum + u.request_count, 0) ?? 0;

  return (
    <AppShell title="AI Governance">
      <div className="space-y-6">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <StatCard label="AI requests" value={String(totalRequests)} />
          <StatCard label="Estimated cost" value={`$${totalCost.toFixed(4)}`} hint="From configured pricing metadata" />
          <StatCard label="Models used" value={String(usage.data?.length ?? 0)} />
        </div>

        <Card>
          <div className="mb-3 text-sm font-medium text-ink-primary">Usage by model</div>
          {usage.isLoading && <LoadingState />}
          {usage.error && <ErrorState message={usage.error.message} />}
          {usage.data && (
            <Table headers={["Model", "Requests", "Input tokens", "Output tokens", "Est. cost"]}>
              {usage.data.map((u) => (
                <tr key={u.group}>
                  <td className="px-4 py-2.5 text-ink-primary">{u.group}</td>
                  <td className="px-4 py-2.5 text-ink-secondary">{u.request_count}</td>
                  <td className="px-4 py-2.5 text-ink-secondary">{u.total_input_tokens}</td>
                  <td className="px-4 py-2.5 text-ink-secondary">{u.total_output_tokens}</td>
                  <td className="px-4 py-2.5 text-ink-secondary">
                    {u.total_estimated_cost_usd !== null ? `$${u.total_estimated_cost_usd.toFixed(4)}` : "—"}
                  </td>
                </tr>
              ))}
            </Table>
          )}
        </Card>

        <Card>
          <div className="mb-3 text-sm font-medium text-ink-primary">Recent audit events</div>
          {audit.data && (
            <Table headers={["Action", "Target", "When"]}>
              {audit.data.slice(0, 50).map((e) => (
                <tr key={e.id}>
                  <td className="px-4 py-2.5 text-ink-primary">{e.action}</td>
                  <td className="px-4 py-2.5 text-ink-secondary">
                    {e.target_type}:{e.target_id.slice(0, 8)}
                  </td>
                  <td className="px-4 py-2.5 text-ink-muted">{new Date(e.created_at).toLocaleString()}</td>
                </tr>
              ))}
            </Table>
          )}
        </Card>
      </div>
    </AppShell>
  );
}
