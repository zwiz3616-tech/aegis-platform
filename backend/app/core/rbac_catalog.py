"""Canonical permission catalog and system-role → permission grants.

Loaded once by the DB seed and by org bootstrap (register-organization) so
every organization gets consistent system roles.
"""

PERMISSIONS = [
    ("executive.read", "View executive dashboard"),
    ("finance.read", "View financial records and budgets"),
    ("finance.write", "Create/edit financial records and budgets"),
    ("operations.read", "View operational KPIs, tasks, incidents"),
    ("operations.write", "Edit operational KPIs, tasks, incidents"),
    ("knowledge.read", "Search and view corporate knowledge documents"),
    ("knowledge.write", "Upload/delete corporate knowledge documents"),
    ("conversations.use", "Use the AEGIS AI assistant"),
    ("agents.read", "View AI agents"),
    ("agents.write", "Create/edit AI agents"),
    ("agents.publish", "Publish/disable AI agents"),
    ("workflows.read", "View workflows"),
    ("workflows.write", "Create/edit workflows"),
    ("workflows.execute", "Execute workflows"),
    ("workflows.approve", "Approve/reject pending approvals"),
    ("risk.read", "View risk register and compliance tasks"),
    ("risk.write", "Edit risk register and compliance tasks"),
    ("reports.read", "View and export reports"),
    ("reports.write", "Generate reports"),
    ("governance.read", "View AI governance and audit data"),
    ("users.read", "View organization users"),
    ("users.write", "Invite/edit organization users"),
    ("org.admin", "Manage organization settings, roles, integrations"),
]

SYSTEM_ROLES: dict[str, list[str]] = {
    "org_admin": [code for code, _ in PERMISSIONS],
    "executive": [
        "executive.read", "finance.read", "operations.read", "knowledge.read",
        "conversations.use", "agents.read", "workflows.read", "workflows.approve",
        "risk.read", "reports.read", "reports.write", "governance.read", "users.read",
    ],
    "manager": [
        "executive.read", "finance.read", "operations.read", "operations.write",
        "knowledge.read", "knowledge.write", "conversations.use", "agents.read",
        "workflows.read", "workflows.execute", "risk.read", "risk.write",
        "reports.read", "reports.write",
    ],
    "employee": [
        "operations.read", "knowledge.read", "conversations.use",
        "agents.read", "workflows.read", "reports.read",
    ],
}
