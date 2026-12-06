"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AppShell } from "@/components/AppShell";
import { Badge, Card, ErrorState, LoadingState } from "@/components/ui";
import { WorkflowEditor } from "@/components/workflow/WorkflowEditor";
import type { BackendWorkflowDefinition } from "@/components/workflow/types";
import { apiRequest, ApiError } from "@/lib/api-client";

interface WorkflowDetail {
  id: string;
  name: string;
  status: string;
  definition: BackendWorkflowDefinition;
  version: number;
}

interface ExecutionResult {
  id: string;
  status: string;
  steps: { node_id: string; type: string; status: string }[];
}

export default function WorkflowEditPage() {
  const params = useParams<{ id: string }>();
  const queryClient = useQueryClient();
  const { data, isLoading, error } = useQuery<WorkflowDetail, ApiError>({
    queryKey: ["workflow", params.id],
    queryFn: () => apiRequest<WorkflowDetail>(`/workflows/${params.id}`),
  });
  const [saving, setSaving] = useState(false);
  const [execution, setExecution] = useState<ExecutionResult | null>(null);
  const [running, setRunning] = useState(false);

  async function handleSave(definition: BackendWorkflowDefinition) {
    if (!data) return;
    setSaving(true);
    try {
      await apiRequest(`/workflows/${data.id}`, { method: "PATCH", body: { name: data.name, definition } });
      queryClient.invalidateQueries({ queryKey: ["workflow", params.id] });
    } finally {
      setSaving(false);
    }
  }

  async function handleActivate() {
    if (!data) return;
    await apiRequest(`/workflows/${data.id}/activate`, { method: "POST" });
    queryClient.invalidateQueries({ queryKey: ["workflow", params.id] });
  }

  async function handleRun() {
    if (!data) return;
    setRunning(true);
    try {
      const result = await apiRequest<ExecutionResult>(`/workflows/${data.id}/execute`, {
        method: "POST",
        body: { input_context: {} },
      });
      setExecution(result);
    } finally {
      setRunning(false);
    }
  }

  return (
    <AppShell title="Workflow Automation">
      {isLoading && <LoadingState />}
      {error && <ErrorState message={error.message} />}
      {data && (
        <div className="space-y-4">
          <Card className="flex items-center justify-between">
            <div>
              <div className="font-medium text-ink-primary">{data.name}</div>
              <div className="text-xs text-ink-secondary">
                Version {data.version} · <Badge tone={data.status === "active" ? "success" : "neutral"}>{data.status}</Badge>
              </div>
            </div>
            <div className="flex gap-2">
              {data.status !== "active" && (
                <button
                  onClick={handleActivate}
                  className="rounded-md border border-surface-border px-3 py-1.5 text-xs text-ink-secondary hover:text-ink-primary"
                >
                  Activate
                </button>
              )}
              <button
                onClick={handleRun}
                disabled={running}
                className="rounded-md bg-accent-blue px-3 py-1.5 text-xs font-medium text-white disabled:opacity-60"
              >
                {running ? "Running…" : "Run now"}
              </button>
            </div>
          </Card>

          <WorkflowEditor initialDefinition={data.definition} onSave={handleSave} saving={saving} />

          {execution && (
            <Card>
              <div className="mb-2 text-sm font-medium text-ink-primary">
                Execution {execution.id.slice(0, 8)} — <Badge tone={execution.status === "succeeded" ? "success" : execution.status === "paused" ? "warning" : "danger"}>{execution.status}</Badge>
              </div>
              <ol className="space-y-1 text-xs text-ink-secondary">
                {execution.steps.map((s, i) => (
                  <li key={i}>
                    {s.node_id} ({s.type}) — {s.status}
                  </li>
                ))}
              </ol>
            </Card>
          )}
        </div>
      )}
    </AppShell>
  );
}
