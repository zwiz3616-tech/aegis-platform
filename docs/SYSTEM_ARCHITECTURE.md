# AEGIS — System Architecture

## 1. Stack
- **Frontend**: Next.js 14 (App Router), TypeScript (strict), Tailwind CSS, a
  small hand-rolled design-system layer (tokens + primitives), TanStack Query
  for server-state, Recharts for charts.
- **Backend**: FastAPI (Python 3.12, typed), SQLAlchemy 2.0 (async),
  Alembic migrations, Pydantic v2 schemas.
- **Database**: PostgreSQL 16 + `pgvector` extension (embeddings).
- **AI provider**: Anthropic Claude via a provider-abstraction layer
  (`backend/app/ai/providers/`), server-side only.
- **Agent orchestration**: LangGraph for the Agent Studio runtime's multi-step
  tool-calling loop, wrapped with step/time/tool budgets.
- **Auth**: JWT access + refresh tokens, `passlib[bcrypt]` password hashing,
  server-side session/session-revocation table.
- **Deployment**: Docker + Docker Compose (api, web, db, optional worker).

## 2. High-level topology

```
┌─────────────┐      HTTPS       ┌──────────────────┐
│  Next.js Web │ ───────────────▶ │   FastAPI API      │
│ (browser)    │ ◀─ JSON/SSE ──── │  /api/v1/*          │
└─────────────┘                  └─────────┬─────────┘
                                            │ SQLAlchemy (async)
                                  ┌─────────▼─────────┐
                                  │ PostgreSQL 16      │
                                  │ + pgvector         │
                                  └─────────┬─────────┘
                                            │
                                  ┌─────────▼─────────┐
                                  │ Anthropic Claude    │
                                  │ (server-side only)  │
                                  └────────────────────┘
```

The browser never talks to Postgres or Claude directly. All AI calls, tool
execution, and vector search happen inside the API process (or a worker
process for longer agent/workflow runs), under the authenticated user's
permission context.

## 3. Backend layering
```
backend/app/
  api/v1/<module>/routes.py      # HTTP only: parse request, call service, map errors
  schemas/<module>.py            # Pydantic request/response models
  services/<module>_service.py   # business logic, orchestrates repositories
  repositories/<module>_repo.py  # SQLAlchemy queries, tenant-scoped
  models/<module>.py             # SQLAlchemy ORM models
  ai/providers/                  # provider abstraction (Anthropic now, extensible)
  ai/tools/                      # tool registry + server-side validated tool impls
  agents/                        # LangGraph agent runtime
  workflows/                     # sequential workflow execution engine
  core/                          # config, db session, security, deps, logging
```
Route handlers contain no business logic — they call a service, which calls
repositories. This keeps tenant-scoping and permission checks centralized and
testable independent of HTTP.

## 4. Tenant isolation
Every tenant-owned table carries `organization_id`. All repository queries
take the authenticated user's `organization_id` from the **server-derived**
request context (JWT claims → DB lookup), never from a client-supplied field.
A shared Postgres RLS-style discipline is enforced at the ORM layer via a
`TenantScopedRepository` base class that injects `WHERE organization_id = :org_id`
on every query; direct unscoped queries are disallowed by code review
convention and covered by isolation tests (see
[SECURITY_DESIGN.md](./SECURITY_DESIGN.md)).

## 5. AI tool-calling flow
1. User message → `ConversationService` persists message, builds context.
2. Claude provider call with tool definitions from the `ToolRegistry`.
3. If Claude requests a tool call, the **server** validates: does this user/org
   have permission for this tool, are arguments well-formed, is this a
   consequential action requiring approval?
4. Non-consequential tools (`get_*`, `search_*`) execute immediately and
   return structured results to the model.
5. Consequential tools (`create_approval_request`, `create_business_report`)
   either execute directly (reports) or create an `ApprovalRequest` row and
   return a pending-approval result — never silently act on the user's behalf.
6. Every tool call is written to `model_usage`/`audit_event` tables.

## 6. RAG pipeline
Upload → MIME/size validation → store file (local disk volume in dev, S3-
compatible in prod via an storage adapter interface) → extract text
(`pypdf`, `python-docx`, `openpyxl`, plain read for txt/csv) → chunk
(~500 tokens, 50 overlap) → embed (Claude-compatible embedding model config,
pluggable) → store vectors in `document_chunks.embedding vector(1536)` →
cosine-similarity retrieval scoped to the user's accessible collections →
Claude answer generation with citations mapped back to `(document_id,
chunk_id)`.

## 7. Workflow engine
Workflows are a persisted DAG-as-JSON (`workflow_versions.definition`) of
typed steps (`trigger`, `condition`, `ai_processing`, `api_request`,
`transform`, `approval`, `notification`, `output`). The v1 engine executes
steps **sequentially** following edges, persists per-step results to
`workflow_executions.steps`, and pauses at `approval` steps until an
`ApprovalRequest` is resolved. The visual editor reads/writes the same JSON
schema — nodes not backed by an implemented step type are marked
"not executable" in the UI, never silently treated as real.

## 8. Observability
Every Claude call, tool execution, agent step, and workflow step writes a row
to `model_usage` (tokens, latency, provider/model, estimated cost from a
configurable pricing table) and `audit_event` (actor, action, target,
before/after where applicable). The Governance console reads only from these
tables — it never estimates figures that weren't recorded.
