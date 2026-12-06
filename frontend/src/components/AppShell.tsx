"use client";

import { Sidebar } from "./Sidebar";
import { Header } from "./Header";
import { RequireAuth } from "./RequireAuth";

export function AppShell({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <RequireAuth>
      <div className="flex min-h-screen bg-surface">
        <Sidebar />
        <div className="flex-1 flex flex-col min-w-0">
          <Header title={title} />
          <main className="flex-1 overflow-y-auto aegis-scrollbar p-6">{children}</main>
        </div>
      </div>
    </RequireAuth>
  );
}
