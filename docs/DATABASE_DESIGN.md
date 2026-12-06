# AEGIS — Database Design

PostgreSQL 16, `pgvector` extension enabled in the first migration. All tables
use `uuid` primary keys (`gen_random_uuid()`), `created_at`/`updated_at`
timestamps, and `organization_id` (FK) on every tenant-owned table except
`organizations` itself and platform-level lookup tables.

## Core / Identity
- **organizations**(id, name, slug, plan, is_demo, created_at)
- **users**(id, email, hashed_password, full_name, is_super_admin, is_active,
  created_at)
- **memberships**(id, user_id, organization_id, role_id, department_id,
  status) — a user's membership in one org, with a role and optional
  department
- **roles**(id, organization_id?, name, is_system) — system roles
  (super_admin, org_admin, executive, manager, employee) + custom roles
- **permissions**(id, code, description) — e.g. `finance.read`,
  `finance.write`, `agents.publish`, `workflows.approve`
- **role_permissions**(role_id, permission_id)
- **departments**(id, organization_id, name, parent_department_id)
- **business_units**(id, organization_id, name)
- **audit_event**(id, organization_id, actor_user_id, action, target_type,
  target_id, metadata jsonb, created_at)
- **sessions** (refresh-token table: id, user_id, token_hash, expires_at,
  revoked_at)

## Financial
- **financial_records**(id, organization_id, department_id, category
  [revenue|expense], amount, currency, record_date, source, is_demo_data)
- **budgets**(id, organization_id, department_id, period_start, period_end,
  category, planned_amount)
- **budget_actuals_view** (SQL view joining budgets ↔ financial_records for
  variance) — deterministic, computed in SQL/service layer, never by the LLM

## Operations
- **operational_kpis**(id, organization_id, department_id, name, target_value,
  actual_value, unit, period)
- **tasks**(id, organization_id, department_id, assignee_id, title, status,
  due_date, sla_hours)
- **incidents**(id, organization_id, department_id, title, severity, status,
  detected_at, resolved_at, rule_id nullable)
- **exception_rules**(id, organization_id, name, metric, operator,
  threshold, is_active) — configurable rule definitions that generate
  `incidents` when evaluated against `operational_kpis`

## Corporate Knowledge (RAG)
- **collections**(id, organization_id, name, access_role_min)
- **documents**(id, organization_id, collection_id, uploaded_by, filename,
  mime_type, size_bytes, storage_path, status
  [pending|processing|ready|failed], checksum)
- **document_chunks**(id, document_id, chunk_index, content, token_count,
  embedding float[1536])
- In this build, `embedding` is a plain `float[]` column and similarity is
  computed in Python, because pgvector has no official Windows binary and
  this environment has no Visual Studio/nmake toolchain to build it from
  source (and we won't load an unverified third-party binary into Postgres).
  On Linux/macOS or in Docker, swap this column for pgvector's `vector(1536)`
  type and add `CREATE INDEX ... USING hnsw (embedding vector_cosine_ops)` —
  the rest of the RAG pipeline is unchanged. See DEVELOPMENT_STATUS.md.

## AI / Conversations
- **conversations**(id, organization_id, user_id, agent_id nullable, title,
  created_at)
- **messages**(id, conversation_id, role [user|assistant|tool], content,
  tool_calls jsonb, citations jsonb, created_at)
- **model_usage**(id, organization_id, provider, model, request_type
  [chat|embedding|agent|workflow], input_tokens, output_tokens,
  latency_ms, estimated_cost_usd nullable, status, created_at)

## Agents
- **agents**(id, organization_id, name, purpose, system_instructions,
  provider, model, max_steps, max_duration_seconds, status
  [draft|published|disabled], created_by)
- **agent_tools**(agent_id, tool_code)
- **agent_collections**(agent_id, collection_id)
- **agent_executions**(id, agent_id, user_id, input, steps jsonb,
  tool_calls jsonb, model_usage_id, duration_ms, result, error nullable,
  approval_status [n/a|pending|approved|rejected])

## Workflows
- **workflows**(id, organization_id, name, status [draft|active|disabled],
  created_by)
- **workflow_versions**(id, workflow_id, version, definition jsonb,
  is_current)
- **workflow_executions**(id, workflow_id, workflow_version_id,
  triggered_by, status [running|paused|succeeded|failed],
  current_step_id, steps jsonb, started_at, finished_at)
- **approval_requests**(id, organization_id, type
  [workflow_step|agent_action|report], target_type, target_id, requested_by,
  status [pending|approved|rejected], decided_by, decided_at, reason)

## Risk & Compliance
- **risks**(id, organization_id, title, category, likelihood, impact,
  score, owner_id, status, mitigation)
- **compliance_tasks**(id, organization_id, title, policy_id, due_date,
  status, assignee_id)
- **policy_documents**(id, organization_id, title, document_id FK → documents)
- **evidence_records**(id, compliance_task_id, document_id, note)

## Reports
- **report_templates**(id, organization_id?, name, module, query_spec jsonb)
- **reports**(id, organization_id, template_id, generated_by, parameters
  jsonb, source_refs jsonb, file_path, created_at)

## Integrations
- **integrations**(id, organization_id, name, provider, auth_type,
  config jsonb, status [not_connected|connected|error], last_synced_at)

## Governance / Evaluation
- **evaluation_records**(id, organization_id, agent_id nullable, name,
  input, expected, actual, score, created_at)

## Indexing & constraints
- Every FK indexed. Composite index `(organization_id, created_at)` on
  high-volume tables (`audit_event`, `model_usage`, `financial_records`).
- `UNIQUE(organization_id, slug)` style constraints wherever a human-facing
  name must be unique per tenant.
- All cross-tenant foreign keys forbidden by convention + covered by a tenant-
  isolation test suite (see SECURITY_DESIGN.md §4).

Migrations live in `backend/alembic/versions/`; see
[IMPLEMENTATION_ROADMAP.md](./IMPLEMENTATION_ROADMAP.md) for the order tables
land in.
