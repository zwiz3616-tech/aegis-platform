export function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return (
    <div className={`rounded-lg border border-surface-border bg-surface-card p-5 ${className}`}>{children}</div>
  );
}

export function StatCard({
  label,
  value,
  hint,
  tone = "neutral",
}: {
  label: string;
  value: string;
  hint?: string;
  tone?: "neutral" | "positive" | "negative";
}) {
  const toneClass =
    tone === "positive" ? "text-state-success" : tone === "negative" ? "text-state-danger" : "text-ink-primary";
  return (
    <Card>
      <div className="text-xs font-medium uppercase tracking-wide text-ink-muted">{label}</div>
      <div className={`mt-2 text-2xl font-semibold ${toneClass}`}>{value}</div>
      {hint && <div className="mt-1 text-xs text-ink-secondary">{hint}</div>}
    </Card>
  );
}

export function Badge({ children, tone = "neutral" }: { children: React.ReactNode; tone?: "neutral" | "success" | "warning" | "danger" | "gold" }) {
  const toneClass = {
    neutral: "bg-surface-raised text-ink-secondary border-surface-border",
    success: "bg-state-success/10 text-state-success border-state-success/30",
    warning: "bg-state-warning/10 text-state-warning border-state-warning/30",
    danger: "bg-state-danger/10 text-state-danger border-state-danger/30",
    gold: "bg-accent-gold/10 text-accent-gold border-accent-gold/30",
  }[tone];
  return (
    <span className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium ${toneClass}`}>
      {children}
    </span>
  );
}

export function EmptyState({ title, hint }: { title: string; hint?: string }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-surface-border py-12 text-center">
      <div className="text-sm font-medium text-ink-secondary">{title}</div>
      {hint && <div className="mt-1 text-xs text-ink-muted">{hint}</div>}
    </div>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div className="rounded-lg border border-state-danger/30 bg-state-danger/5 px-4 py-3 text-sm text-state-danger">
      {message}
    </div>
  );
}

export function LoadingState() {
  return <div className="py-12 text-center text-sm text-ink-muted">Loading…</div>;
}

export function Table({ headers, children }: { headers: string[]; children: React.ReactNode }) {
  return (
    <div className="overflow-x-auto rounded-lg border border-surface-border">
      <table className="w-full text-left text-sm">
        <thead className="bg-surface-raised text-ink-muted">
          <tr>
            {headers.map((h) => (
              <th key={h} className="px-4 py-2.5 text-xs font-medium uppercase tracking-wide">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-surface-border">{children}</tbody>
      </table>
    </div>
  );
}
