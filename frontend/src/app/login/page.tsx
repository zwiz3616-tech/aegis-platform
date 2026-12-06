"use client";

import { useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { ApiError } from "@/lib/api-client";

export default function LoginPage() {
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);
    try {
      await login(email, password);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to sign in");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen bg-surface flex items-center justify-center px-4">
      <div className="w-full max-w-sm">
        <div className="mb-8 text-center">
          <div className="text-2xl font-semibold tracking-tight text-ink-primary">AEGIS</div>
          <p className="mt-1 text-sm text-ink-secondary">
            Enterprise Intelligence. Autonomous Operations. Controlled AI.
          </p>
        </div>
        <form
          onSubmit={handleSubmit}
          className="rounded-lg border border-surface-border bg-surface-card p-6 shadow-xl"
        >
          <label className="block text-xs font-medium text-ink-secondary mb-1">Work email</label>
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full rounded-md border border-surface-border bg-surface-raised px-3 py-2 text-sm text-ink-primary outline-none focus:border-accent-blue"
            placeholder="you@company.com"
          />
          <label className="block text-xs font-medium text-ink-secondary mb-1 mt-4">Password</label>
          <input
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full rounded-md border border-surface-border bg-surface-raised px-3 py-2 text-sm text-ink-primary outline-none focus:border-accent-blue"
            placeholder="••••••••"
          />
          {error && <p className="mt-3 text-sm text-state-danger">{error}</p>}
          <button
            type="submit"
            disabled={isSubmitting}
            className="mt-5 w-full rounded-md bg-accent-blue py-2 text-sm font-medium text-white transition hover:bg-accent-blueMuted disabled:opacity-60"
          >
            {isSubmitting ? "Signing in…" : "Sign in"}
          </button>
        </form>
        <p className="mt-4 text-center text-xs text-ink-muted">
          Demo tenant: admin@aegis-demo.com / DemoPass123!
        </p>
      </div>
    </div>
  );
}
