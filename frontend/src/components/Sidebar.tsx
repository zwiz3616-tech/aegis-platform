"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const PRIMARY_NAV = [
  { href: "/executive", label: "Executive Command Centre" },
  { href: "/intelligence", label: "AEGIS Intelligence" },
  { href: "/finance", label: "Financial Intelligence" },
  { href: "/operations", label: "Operations Intelligence" },
  { href: "/knowledge", label: "Corporate Knowledge" },
  { href: "/agents", label: "AI Agent Studio" },
  { href: "/workflows", label: "Workflow Automation" },
  { href: "/risk", label: "Risk and Compliance" },
  { href: "/reports", label: "Reports and Analytics" },
  { href: "/governance", label: "AI Governance" },
];

const ADMIN_NAV = [
  { href: "/admin/organization", label: "Organization" },
  { href: "/admin/users", label: "User Management" },
  { href: "/admin/integrations", label: "Integrations" },
];

export function Sidebar() {
  const pathname = usePathname();

  function isActive(href: string) {
    return pathname === href || pathname?.startsWith(href + "/");
  }

  return (
    <aside className="hidden md:flex w-64 flex-col border-r border-surface-border bg-surface-raised">
      <div className="px-5 py-5">
        <div className="text-lg font-semibold tracking-tight text-ink-primary">AEGIS</div>
        <div className="text-[11px] text-ink-muted">Intelligence &amp; Operations</div>
      </div>
      <nav className="flex-1 overflow-y-auto aegis-scrollbar px-3">
        <NavGroup items={PRIMARY_NAV} isActive={isActive} />
        <div className="mt-6 px-2 text-[10px] font-semibold uppercase tracking-wider text-ink-muted">
          Administration
        </div>
        <NavGroup items={ADMIN_NAV} isActive={isActive} />
      </nav>
    </aside>
  );
}

function NavGroup({
  items,
  isActive,
}: {
  items: { href: string; label: string }[];
  isActive: (href: string) => boolean;
}) {
  return (
    <ul className="mt-2 space-y-0.5">
      {items.map((item) => (
        <li key={item.href}>
          <Link
            href={item.href}
            className={`block rounded-md px-3 py-2 text-sm transition ${
              isActive(item.href)
                ? "bg-accent-blueMuted/40 text-ink-primary"
                : "text-ink-secondary hover:bg-surface-card hover:text-ink-primary"
            }`}
          >
            {item.label}
          </Link>
        </li>
      ))}
    </ul>
  );
}
