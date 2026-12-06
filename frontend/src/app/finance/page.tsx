"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AppShell } from "@/components/AppShell";
import { Card, ErrorState, LoadingState, Table } from "@/components/ui";
import { apiRequest, ApiError } from "@/lib/api-client";

interface FinancialRecord {
  id: string;
  category: string;
  amount: number;
  currency: string;
  record_date: string;
  is_demo_data: boolean;
}

export default function FinancePage() {
  const queryClient = useQueryClient();
  const { data, isLoading, error } = useQuery<FinancialRecord[], ApiError>({
    queryKey: ["finance-records"],
    queryFn: () => apiRequest<FinancialRecord[]>("/finance/records"),
  });
  const [category, setCategory] = useState("revenue");
  const [amount, setAmount] = useState("");
  const [date, setDate] = useState(new Date().toISOString().slice(0, 10));
  const [submitting, setSubmitting] = useState(false);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    try {
      await apiRequest("/finance/records", {
        method: "POST",
        body: { category, amount: Number(amount), record_date: date },
      });
      setAmount("");
      queryClient.invalidateQueries({ queryKey: ["finance-records"] });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AppShell title="Financial Intelligence">
      <div className="space-y-6">
        <Card>
          <form onSubmit={handleCreate} className="flex flex-wrap items-end gap-3">
            <div>
              <label className="block text-xs text-ink-secondary mb-1">Category</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="rounded-md border border-surface-border bg-surface-raised px-3 py-2 text-sm text-ink-primary"
              >
                <option value="revenue">Revenue</option>
                <option value="expense">Expense</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-ink-secondary mb-1">Amount (USD)</label>
              <input
                required
                type="number"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                className="w-32 rounded-md border border-surface-border bg-surface-raised px-3 py-2 text-sm text-ink-primary"
              />
            </div>
            <div>
              <label className="block text-xs text-ink-secondary mb-1">Date</label>
              <input
                type="date"
                value={date}
                onChange={(e) => setDate(e.target.value)}
                className="rounded-md border border-surface-border bg-surface-raised px-3 py-2 text-sm text-ink-primary"
              />
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-md bg-accent-blue px-4 py-2 text-sm font-medium text-white disabled:opacity-60"
            >
              Add record
            </button>
          </form>
        </Card>

        {isLoading && <LoadingState />}
        {error && <ErrorState message={error.message} />}
        {data && (
          <Table headers={["Category", "Amount", "Date", "Demo"]}>
            {data.map((r) => (
              <tr key={r.id}>
                <td className="px-4 py-2.5 capitalize text-ink-primary">{r.category}</td>
                <td className="px-4 py-2.5 text-ink-primary">
                  {new Intl.NumberFormat("en-US", { style: "currency", currency: r.currency }).format(r.amount)}
                </td>
                <td className="px-4 py-2.5 text-ink-secondary">{r.record_date}</td>
                <td className="px-4 py-2.5 text-ink-muted">{r.is_demo_data ? "Yes" : "No"}</td>
              </tr>
            ))}
          </Table>
        )}
      </div>
    </AppShell>
  );
}
