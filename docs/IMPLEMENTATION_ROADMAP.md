# AEGIS — Implementation Roadmap

Phases match the master spec. Each phase ends with: tests run, errors fixed,
security review, docs updated, `DEVELOPMENT_STATUS.md` updated.

- **Phase 1 — Done**: repo inspected, toolchain installed (Git, Python 3.12,
  Node LTS, PostgreSQL 16), planning docs (this set).
- **Phase 2**: project scaffolding, design system, app shell, DB + migrations
  (identity/tenant tables), auth (register-org, login, refresh, RBAC deps).
- **Phase 3**: Executive dashboard + org/department/financial/operational
  seed data + deterministic metrics endpoints.
- **Phase 4**: Claude provider integration, conversation system (persisted,
  streaming), initial tool registry wired to real services.
- **Phase 5**: Document upload → extraction → chunking → embeddings
  (pgvector) → retrieval → cited answers.
- **Phase 6**: Agent Studio CRUD + LangGraph-based bounded runtime + 2 seeded
  example agents.
- **Phase 7**: Sequential workflow engine (3 real step types) + approvals +
  visual editor bound to the same schema.
- **Phase 8**: Finance module depth (variance, CSV import/export), risk
  register, compliance tasks, report templates + PDF/CSV export.
- **Phase 9**: Governance console (usage, audit, agent/workflow execution
  views) reading only recorded data.
- **Phase 10**: test suites (unit, integration, isolation, RAG, workflow,
  Playwright e2e), Docker Compose, deployment docs.

## Status tracking
Progress, what's real vs. stubbed, and known gaps are tracked in
[DEVELOPMENT_STATUS.md](./DEVELOPMENT_STATUS.md) — updated at the end of
every phase, not just at the end of the project.
