"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { Card } from "@/components/ui";
import { WorkflowEditor } from "@/components/workflow/WorkflowEditor";
import type { BackendWorkflowDefinition } from "@/components/workflow/types";
import { apiRequest } from "@/lib/api-client";

export default function NewWorkflowPage() {
  const router = useRouter();
  const [name, setName] = useState("New workflow");
  const [saving, setSaving] = useState(false);

  async function handleSave(definition: BackendWorkflowDefinition) {
    setSaving(true);
    try {
      const workflow = await apiRequest<{ id: string }>("/workflows", {
        method: "POST",
        body: { name, definition },
      });
      router.push(`/workflows/${workflow.id}`);
    } finally {
      setSaving(false);
    }
  }

  return (
    <AppShell title="Workflow Automation">
      <Card className="mb-4">
        <label className="block text-xs text-ink-secondary mb-1">Workflow name</label>
        <input
          value={name}
          onChange={(e) => setName(e.target.value)}
          className="w-full max-w-sm rounded-md border border-surface-border bg-surface-raised px-3 py-2 text-sm text-ink-primary"
        />
      </Card>
      <WorkflowEditor onSave={handleSave} saving={saving} />
    </AppShell>
  );
}
