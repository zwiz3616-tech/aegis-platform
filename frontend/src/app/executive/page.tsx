"use client";

import { useQuery } from "@tanstack/react-query";
import { AppShell } from "@/components/AppShell";
import { Badge, Card, ErrorState, LoadingState, StatCard } from "@/components/ui";
import { apiRequest, ApiError } from "@/lib/api-client";
import type { ExecutiveOverview } from "@/lib/types";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";

function formatCurrency(value: number): string {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(value);
}

export default function ExecutivePage() {
  const { data, isLoading, error } = useQuery<ExecutiveOverview, ApiError>({
    queryKey: ["executive-overview"],
    queryFn: () => apiRequest<ExecutiveOverview>("/executive/overview"),
  });

  return (
    <AppShell title="Executive Command Centre">
      {isLoading && <LoadingState />}
      {error && <ErrorState message={error.message} />}
      {data && (
        <div className="space-y-6">
          {data.is_demo_data && (
            <Badge tone="gold">Synthetic demo data — not real financial records</Badge>
          )}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard label="Revenue (90d)" value={formatCurrency(data.total_revenue)} />
            <StatCard label="Expense (90d)" value={formatCurrency(data.total_expense)} />
            <StatCard
              label="Profit"
              value={formatCurrency(data.profit)}
              hint={data.margin_pct !== null ? `${data.margin_pct.toFixed(1)}% margin` : undefined}
              tone={data.profit >= 0 ? "positive" : "negative"}
            />
            <StatCard
              label="Budget variance"
              value={data.budget_variance_pct !== null ? `${data.budget_variance_pct.toFixed(1)}%` : "—"}
              hint={`Planned ${formatCurrency(data.budget_planned)} vs actual ${formatCurrency(data.budget_actual)}`}
              tone={data.budget_variance_pct !== null && data.budget_variance_pct > 0 ? "negative" : "positive"}
            />
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            <StatCard label="Open risks" value={String(data.open_risks)} />
            <StatCard label="Outstanding approvals" value={String(data.outstanding_approvals)} />
            <StatCard label="Open incidents" value={String(data.open_incidents)} />
          </div>

          <Card>
            <div className="mb-3 text-sm font-medium text-ink-primary">Revenue vs. expense</div>
            <ResponsiveContainer width="100%" height={260}>
              <BarChart
                data={[
                  { name: "Revenue", value: data.total_revenue },
                  { name: "Expense", value: data.total_expense },
                ]}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#243456" />
                <XAxis dataKey="name" stroke="#9aa8c7" fontSize={12} />
                <YAxis stroke="#9aa8c7" fontSize={12} tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} />
                <Tooltip
                  contentStyle={{ background: "#141f36", border: "1px solid #243456", color: "#e7ecf7" }}
                  formatter={(v: number) => formatCurrency(v)}
                />
                <Bar dataKey="value" fill="#4f7cff" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </Card>

          <p className="text-xs text-ink-muted">
            Period {data.period_start} – {data.period_end}. All figures computed directly from stored financial
            and operational records (see SYSTEM_ARCHITECTURE.md §5-6) — this panel shows actual metrics only; AI
            interpretation lives in AEGIS Intelligence.
          </p>
        </div>
      )}
    </AppShell>
  );
}
