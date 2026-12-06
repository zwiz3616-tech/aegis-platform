"use client";

import { useQuery } from "@tanstack/react-query";
import { AppShell } from "@/components/AppShell";
import { Badge, ErrorState, LoadingState, Table } from "@/components/ui";
import { apiRequest, ApiError } from "@/lib/api-client";
import type { RiskItem } from "@/lib/types";

export default function RiskPage() {
  const { data, isLoading, error } = useQuery<RiskItem[], ApiError>({
    queryKey: ["risks"],
    queryFn: () => apiRequest<RiskItem[]>("/risks"),
  });

  return (
    <AppShell title="Risk and Compliance">
      {isLoading && <LoadingState />}
      {error && <ErrorState message={error.message} />}
      {data && (
        <Table headers={["Risk", "Category", "Score", "Status", "Mitigation"]}>
          {data.map((r) => (
            <tr key={r.id}>
              <td className="px-4 py-2.5 text-ink-primary">{r.title}</td>
              <td className="px-4 py-2.5 capitalize text-ink-secondary">{r.category}</td>
              <td className="px-4 py-2.5">
                <Badge tone={r.score >= 12 ? "danger" : r.score >= 6 ? "warning" : "success"}>{r.score}</Badge>
              </td>
              <td className="px-4 py-2.5 text-ink-secondary">{r.status}</td>
              <td className="px-4 py-2.5 text-ink-muted text-xs max-w-xs">{r.mitigation || "—"}</td>
            </tr>
          ))}
        </Table>
      )}
    </AppShell>
  );
}
