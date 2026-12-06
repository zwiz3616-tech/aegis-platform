"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AppShell } from "@/components/AppShell";
import { Badge, Card, ErrorState, LoadingState } from "@/components/ui";
import { apiRequest, ApiError } from "@/lib/api-client";
import type { AgentItem } from "@/lib/types";

export default function AgentsPage() {
  const queryClient = useQueryClient();
  const { data, isLoading, error } = useQuery<AgentItem[], ApiError>({
    queryKey: ["agents"],
    queryFn: () => apiRequest<AgentItem[]>("/agents"),
  });
  const [runningId, setRunningId] = useState<string | null>(null);
  const [testInput, setTestInput] = useState("Summarize our executive overview.");
  const [result, setResult] = useState<string | null>(null);

  async function publish(id: string) {
    await apiRequest(`/agents/${id}/publish`, { method: "POST" });
    queryClient.invalidateQueries({ queryKey: ["agents"] });
  }

  async function run(id: string) {
    setRunningId(id);
    setResult(null);
    try {
      const execution = await apiRequest<{ result: string | null; error: string | null }>(`/agents/${id}/run`, {
        method: "POST",
        body: { input: testInput },
      });
      setResult(execution.error ? `Error: ${execution.error}` : execution.result ?? "(no output)");
    } finally {
      setRunningId(null);
    }
  }

  return (
    <AppShell title="AI Agent Studio">
      {isLoading && <LoadingState />}
      {error && <ErrorState message={error.message} />}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {data?.map((agent) => (
          <Card key={agent.id}>
            <div className="flex items-start justify-between">
              <div>
                <div className="font-medium text-ink-primary">{agent.name}</div>
                <div className="text-xs text-ink-secondary">{agent.purpose}</div>
              </div>
              <Badge tone={agent.status === "published" ? "success" : "neutral"}>{agent.status}</Badge>
            </div>
            <div className="mt-3 text-xs text-ink-muted">
              {agent.model} · max {agent.max_steps} steps · {agent.max_duration_seconds}s limit
            </div>
            <div className="mt-4 flex gap-2">
              {agent.status !== "published" && (
                <button
                  onClick={() => publish(agent.id)}
                  className="rounded-md border border-surface-border px-3 py-1.5 text-xs text-ink-secondary hover:border-accent-blue hover:text-ink-primary"
                >
                  Publish
                </button>
              )}
              {agent.status === "published" && (
                <button
                  onClick={() => run(agent.id)}
                  disabled={runningId === agent.id}
                  className="rounded-md bg-accent-blue px-3 py-1.5 text-xs font-medium text-white disabled:opacity-60"
                >
                  {runningId === agent.id ? "Running…" : "Run"}
                </button>
              )}
            </div>
          </Card>
        ))}
      </div>

      <Card className="mt-6">
        <div className="mb-2 text-sm font-medium text-ink-primary">Test input for Run</div>
        <input
          value={testInput}
          onChange={(e) => setTestInput(e.target.value)}
          className="w-full rounded-md border border-surface-border bg-surface-raised px-3 py-2 text-sm text-ink-primary"
        />
        {result && <div className="mt-3 whitespace-pre-wrap rounded-md bg-surface-raised p-3 text-sm text-ink-primary">{result}</div>}
      </Card>
    </AppShell>
  );
}
