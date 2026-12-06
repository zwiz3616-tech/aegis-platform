# AEGIS — Product Requirements

## 1. Product
**AEGIS** — Enterprise AI Intelligence & Operations Platform.
Tagline: *Enterprise Intelligence. Autonomous Operations. Controlled AI.*

Unifies executive analytics, financial/operational intelligence, a RAG-based
corporate knowledge base, an AI agent runtime, workflow automation, risk &
compliance tracking, reporting, and AI governance/observability behind one
multi-tenant, role-based enterprise shell.

## 2. Users & Roles
| Role | Scope |
|---|---|
| Super Administrator | Cross-organization platform admin |
| Organization Administrator | Full control within one organization (tenant) |
| Executive | Read access to all org intelligence modules, approval authority |
| Department Manager | Read/write within owned department(s) |
| Employee | Scoped read/write to assigned tasks, documents, conversations |

Permissions are enforced server-side via RBAC (role → permission grants) plus
row-level tenant scoping (`organization_id`) and, where relevant,
department-level scoping. The frontend never decides access; it only reflects
what the API returns/allows.

## 3. Module Scope (MVP vs. Roadmap)

This build ships a **working vertical slice** across every module rather than
UI-only screens. "MVP" = real backend + DB + tested logic. "Stub" = schema +
API contract + minimal UI exists, business logic is a documented TODO.

| # | Module | MVP this build |
|---|---|---|
| 1 | Executive Command Centre | Yes — deterministic metrics from seeded DB data |
| 2 | AEGIS Intelligence (AI assistant) | Yes — Claude API, tool-calling, streaming, persisted conversations |
| 3 | Financial Intelligence | Yes — revenue/expense/budget tables + variance calc |
| 4 | Operations Intelligence | Yes — departments, KPIs, tasks, rule-based exceptions |
| 5 | Corporate Knowledge (RAG) | Yes — upload → chunk → embed (pgvector) → retrieve → cite |
| 6 | AI Agent Studio | Yes — agent CRUD + bounded runtime, 2 seeded example agents |
| 7 | Workflow Automation | Partial — sequential engine + 3 real step types; visual editor reads/writes same model |
| 8 | Risk & Compliance | Yes — risk register, scoring, compliance tasks |
| 9 | Reports & Analytics | Partial — report templates render from real data; PDF/CSV export |
| 10 | AI Governance & Observability | Yes — usage/audit logging for every AI/tool/workflow call |

Anything marked "stub" in [DEVELOPMENT_STATUS.md](./DEVELOPMENT_STATUS.md) is
explicitly flagged there — never silently claimed as complete.

## 4. Non-functional requirements
- Multi-tenant isolation enforced at the DB/API layer, never trusted from the client.
- No provider API keys reachable from the browser.
- Every AI tool call, agent execution, and workflow execution is auditable.
- Consequential actions (external side effects, financial/workflow approvals)
  require human approval before execution.
- Deterministic financial/operational calculations — the LLM explains, never
  invents, authoritative numbers.
- Demo data is clearly labeled as synthetic (`is_demo_data` flag + UI badge).

## 5. Out of scope for this build
SSO/SAML federation, billing/metering integration, mobile apps, real external
system integrations (only the adapter framework + CSV/webhook/email stubs with
honest "not connected" states), production Kubernetes manifests (Docker
Compose only).
