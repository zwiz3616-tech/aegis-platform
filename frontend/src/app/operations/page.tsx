"use client";

import { useQuery } from "@tanstack/react-query";
import { AppShell } from "@/components/AppShell";
import { Badge, Card, ErrorState, LoadingState, Table } from "@/components/ui";
import { apiRequest, ApiError } from "@/lib/api-client";
import type { IncidentItem } from "@/lib/types";

interface KPI {
  id: string;
  name: string;
  target_value: number;
  actual_value: number;
  unit: string;
}
interface TaskItem {
  id: string;
  title: string;
  status: string;
  due_date: string | null;
}

export default function OperationsPage() {
  const kpis = useQuery<KPI[], ApiError>({ queryKey: ["ops-kpis"], queryFn: () => apiRequest("/operations/kpis") });
  const tasks = useQuery<TaskItem[], ApiError>({ queryKey: ["ops-tasks"], queryFn: () => apiRequest("/operations/tasks") });
  const incidents = useQuery<IncidentItem[], ApiError>({
    queryKey: ["ops-incidents"],
    queryFn: () => apiRequest("/operations/incidents"),
  });

  return (
    <AppShell title="Operations Intelligence">
      <div className="space-y-6">
        <Card>
          <div className="mb-3 text-sm font-medium text-ink-primary">Operational KPIs</div>
          {kpis.isLoading && <LoadingState />}
          {kpis.error && <ErrorState message={kpis.error.message} />}
          {kpis.data && (
            <Table headers={["KPI", "Target", "Actual", "Status"]}>
              {kpis.data.map((k) => {
                const breached = k.actual_value < k.target_value;
                return (
                  <tr key={k.id}>
                    <td className="px-4 py-2.5 text-ink-primary">{k.name}</td>
                    <td className="px-4 py-2.5 text-ink-secondary">{k.target_value} {k.unit}</td>
                    <td className="px-4 py-2.5 text-ink-secondary">{k.actual_value} {k.unit}</td>
                    <td className="px-4 py-2.5">
                      <Badge tone={breached ? "warning" : "success"}>{breached ? "Below target" : "On target"}</Badge>
                    </td>
                  </tr>
                );
              })}
            </Table>
          )}
        </Card>

        <Card>
          <div className="mb-3 text-sm font-medium text-ink-primary">Open incidents (rule-based exceptions)</div>
          {incidents.data && incidents.data.length > 0 ? (
            <Table headers={["Title", "Severity", "Detected"]}>
              {incidents.data.map((i) => (
                <tr key={i.id}>
                  <td className="px-4 py-2.5 text-ink-primary">{i.title}</td>
                  <td className="px-4 py-2.5">
                    <Badge tone={i.severity === "high" ? "danger" : "warning"}>{i.severity}</Badge>
                  </td>
                  <td className="px-4 py-2.5 text-ink-secondary">{new Date(i.detected_at).toLocaleString()}</td>
                </tr>
              ))}
            </Table>
          ) : (
            <div className="text-sm text-ink-muted">No open incidents.</div>
          )}
        </Card>

        <Card>
          <div className="mb-3 text-sm font-medium text-ink-primary">Tasks</div>
          {tasks.data && (
            <Table headers={["Title", "Status", "Due"]}>
              {tasks.data.map((t) => (
                <tr key={t.id}>
                  <td className="px-4 py-2.5 text-ink-primary">{t.title}</td>
                  <td className="px-4 py-2.5">
                    <Badge tone={t.status === "open" ? "neutral" : "success"}>{t.status}</Badge>
                  </td>
                  <td className="px-4 py-2.5 text-ink-secondary">{t.due_date ? new Date(t.due_date).toLocaleDateString() : "—"}</td>
                </tr>
              ))}
            </Table>
          )}
        </Card>
      </div>
    </AppShell>
  );
}
