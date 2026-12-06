"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AppShell } from "@/components/AppShell";
import { Card, ErrorState, LoadingState, Table } from "@/components/ui";
import { apiRequest, ApiError } from "@/lib/api-client";

interface Membership {
  id: string;
  user_id: string;
  role_id: string;
  status: string;
}

export default function UsersAdminPage() {
  const queryClient = useQueryClient();
  const { data, isLoading, error } = useQuery<Membership[], ApiError>({
    queryKey: ["memberships"],
    queryFn: () => apiRequest<Membership[]>("/users"),
  });
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState("employee");
  const [tempPassword, setTempPassword] = useState("");
  const [formError, setFormError] = useState<string | null>(null);

  async function invite(e: React.FormEvent) {
    e.preventDefault();
    setFormError(null);
    try {
      await apiRequest("/users", {
        method: "POST",
        body: { email, full_name: fullName, role_name: role, temporary_password: tempPassword },
      });
      setEmail("");
      setFullName("");
      setTempPassword("");
      queryClient.invalidateQueries({ queryKey: ["memberships"] });
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : "Failed to invite user");
    }
  }

  return (
    <AppShell title="User Management">
      <div className="space-y-6">
        <Card>
          <form onSubmit={invite} className="flex flex-wrap items-end gap-3">
            <Field label="Full name"><input required value={fullName} onChange={(e) => setFullName(e.target.value)} className="input" /></Field>
            <Field label="Email"><input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="input" /></Field>
            <Field label="Role">
              <select value={role} onChange={(e) => setRole(e.target.value)} className="input">
                <option value="org_admin">Org Admin</option>
                <option value="executive">Executive</option>
                <option value="manager">Manager</option>
                <option value="employee">Employee</option>
              </select>
            </Field>
            <Field label="Temporary password"><input required value={tempPassword} onChange={(e) => setTempPassword(e.target.value)} className="input" /></Field>
            <button type="submit" className="rounded-md bg-accent-blue px-4 py-2 text-sm font-medium text-white">
              Invite user
            </button>
          </form>
          {formError && <p className="mt-2 text-sm text-state-danger">{formError}</p>}
        </Card>

        {isLoading && <LoadingState />}
        {error && <ErrorState message={error.message} />}
        {data && (
          <Table headers={["User ID", "Role ID", "Status"]}>
            {data.map((m) => (
              <tr key={m.id}>
                <td className="px-4 py-2.5 text-ink-primary">{m.user_id.slice(0, 8)}…</td>
                <td className="px-4 py-2.5 text-ink-secondary">{m.role_id.slice(0, 8)}…</td>
                <td className="px-4 py-2.5 text-ink-secondary">{m.status}</td>
              </tr>
            ))}
          </Table>
        )}
      </div>
    </AppShell>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <label className="block text-xs text-ink-secondary mb-1">{label}</label>
      {children}
    </div>
  );
}
