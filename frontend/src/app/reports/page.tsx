"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AppShell } from "@/components/AppShell";
import { Card, ErrorState, LoadingState } from "@/components/ui";
import { apiRequest, ApiError, API_BASE_URL } from "@/lib/api-client";

interface ReportTemplate {
  id: string;
  name: string;
  module: string;
}

export default function ReportsPage() {
  const { data, isLoading, error } = useQuery<ReportTemplate[], ApiError>({
    queryKey: ["report-templates"],
    queryFn: () => apiRequest<ReportTemplate[]>("/report-templates"),
  });
  const [generatedId, setGeneratedId] = useState<string | null>(null);

  async function generate(templateId: string) {
    const report = await apiRequest<{ id: string }>("/reports", {
      method: "POST",
      body: { template_id: templateId, parameters: {} },
    });
    setGeneratedId(report.id);
  }

  async function downloadExport(format: "csv" | "pdf") {
    if (!generatedId) return;
    const token = window.localStorage.getItem("aegis_access_token");
    const resp = await fetch(`${API_BASE_URL}/reports/${generatedId}/export?format=${format}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!resp.ok) return;
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `report.${format}`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <AppShell title="Reports and Analytics">
      {isLoading && <LoadingState />}
      {error && <ErrorState message={error.message} />}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {data?.map((t) => (
          <Card key={t.id}>
            <div className="font-medium text-ink-primary">{t.name}</div>
            <div className="text-xs text-ink-secondary capitalize">{t.module} module</div>
            <button
              onClick={() => generate(t.id)}
              className="mt-3 rounded-md bg-accent-blue px-3 py-1.5 text-xs font-medium text-white"
            >
              Generate
            </button>
          </Card>
        ))}
      </div>
      {generatedId && (
        <Card className="mt-6">
          <div className="mb-2 text-sm text-ink-primary">Report generated — export:</div>
          <div className="flex gap-3">
            <button onClick={() => downloadExport("csv")} className="text-sm text-accent-blue underline">
              Download CSV
            </button>
            <button onClick={() => downloadExport("pdf")} className="text-sm text-accent-blue underline">
              Download PDF
            </button>
          </div>
        </Card>
      )}
    </AppShell>
  );
}
