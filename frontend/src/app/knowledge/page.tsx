"use client";

import { useRef, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Badge, Card } from "@/components/ui";
import { apiRequest, API_BASE_URL } from "@/lib/api-client";

export default function KnowledgePage() {
  const fileRef = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<{ content: string; score: number }[] | null>(null);

  async function handleUpload() {
    const file = fileRef.current?.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      const token = window.localStorage.getItem("aegis_access_token");
      await fetch(`${API_BASE_URL}/knowledge/documents`, {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: form,
      });
    } finally {
      setUploading(false);
    }
  }

  async function handleSearch() {
    const resp = await apiRequest<{ content: string; score: number }[]>("/knowledge/search", {
      method: "POST",
      body: { query, limit: 5 },
    });
    setResults(resp);
  }

  return (
    <AppShell title="Corporate Knowledge">
      <div className="space-y-6">
        <Card>
          <div className="mb-2 text-sm font-medium text-ink-primary">Upload a document</div>
          <div className="flex gap-2">
            <input ref={fileRef} type="file" accept=".pdf,.docx,.txt,.csv,.xlsx" className="text-sm text-ink-secondary" />
            <button
              onClick={handleUpload}
              disabled={uploading}
              className="rounded-md bg-accent-blue px-4 py-2 text-sm font-medium text-white disabled:opacity-60"
            >
              {uploading ? "Uploading…" : "Upload"}
            </button>
          </div>
          <div className="mt-1 text-xs text-ink-muted">PDF, DOCX, TXT, CSV, XLSX — max 25MB</div>
        </Card>

        <Card>
          <div className="mb-2 text-sm font-medium text-ink-primary">Search corporate knowledge</div>
          <div className="flex gap-2">
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSearch()}
              placeholder="Search documents…"
              className="flex-1 rounded-md border border-surface-border bg-surface-raised px-3 py-2 text-sm text-ink-primary"
            />
            <button
              onClick={handleSearch}
              className="rounded-md border border-surface-border px-4 py-2 text-sm text-ink-secondary hover:text-ink-primary"
            >
              Search
            </button>
          </div>
          {results && (
            <div className="mt-4 space-y-2">
              {results.length === 0 && <div className="text-sm text-ink-muted">No matching chunks found.</div>}
              {results.map((r, i) => (
                <div key={i} className="rounded-md bg-surface-raised p-3 text-sm text-ink-secondary">
                  <Badge>{(r.score * 100).toFixed(0)}% match</Badge>
                  <p className="mt-2 text-ink-primary">{r.content}</p>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </AppShell>
  );
}
