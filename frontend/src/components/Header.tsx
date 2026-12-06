"use client";

import { useAuth } from "@/lib/auth-context";

export function Header({ title }: { title: string }) {
  const { user, logout } = useAuth();

  return (
    <header className="flex items-center justify-between border-b border-surface-border bg-surface px-6 py-4">
      <h1 className="text-lg font-semibold text-ink-primary">{title}</h1>
      <div className="flex items-center gap-4">
        <div className="text-right">
          <div className="text-sm text-ink-primary">{user?.full_name ?? "—"}</div>
          <div className="text-xs text-ink-muted">{user?.email ?? ""}</div>
        </div>
        <button
          onClick={logout}
          className="rounded-md border border-surface-border px-3 py-1.5 text-xs text-ink-secondary hover:border-accent-blue hover:text-ink-primary"
        >
          Sign out
        </button>
      </div>
    </header>
  );
}
