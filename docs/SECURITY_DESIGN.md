# AEGIS — Security Design

## 1. Authentication
- Passwords hashed with bcrypt (`passlib`), never logged or returned.
- JWT access tokens (short-lived, 15 min) + refresh tokens (7 days, stored
  hashed in `sessions`, revocable). Refresh rotation on use.
- Organization onboarding is controlled: `register-organization` creates
  exactly one org + one org_admin; further users are invited, not
  self-registered.

## 2. Authorization (RBAC)
- `permissions` are fine-grained codes (`finance.write`, `agents.publish`,
  `workflows.approve`, ...). `roles` bundle permissions.
  `memberships` link `user ↔ organization ↔ role (↔ department)`.
- A single FastAPI dependency, `require_permission(code)`, resolves the
  current user's effective permissions for the request's organization and
  raises 403 before the route body runs. No route checks permissions
  ad hoc.

## 3. Tenant isolation
- Every tenant-owned table has `organization_id`.
- `organization_id` for a request is derived **only** from the authenticated
  session (JWT → membership lookup), never from a request body, query
  param, or header. Any client-supplied `organization_id` is ignored.
- `TenantScopedRepository` base class injects the `organization_id` filter
  on every `SELECT`/`UPDATE`/`DELETE`; raw unscoped queries require an
  explicit `# tenant-exempt: <reason>` comment and are flagged in review.
- Isolation tests (`backend/tests/test_tenant_isolation.py`) create two
  organizations and assert every list/detail endpoint returns 404/empty for
  the other tenant's IDs.

## 4. AI / tool-calling safety
- Tool execution happens server-side only; the model never receives
  credentials or direct DB/file access — only the structured tool result.
- Every tool call is re-validated against the **calling user's** permissions,
  not the agent's configured permissions alone (an agent cannot grant itself
  more access than its owning user has).
- Consequential tools (reports with side effects, approval creation,
  workflow external-action steps) either are no-ops without approval or
  explicitly create an `approval_requests` row — the model cannot complete a
  consequential action unilaterally.
- Agent runtime enforces `max_steps` and `max_duration_seconds`; a runaway
  loop is killed and recorded as `error: "step_limit_exceeded"` or
  `"timeout"`.
- Provider API keys live only in backend environment variables
  (`ANTHROPIC_API_KEY`), read via `core/config.py`; never serialized into any
  API response or frontend bundle.

## 5. Input & file safety
- All request bodies validated via Pydantic (type + length + enum
  constraints) before reaching service code.
- Upload validation: allow-list MIME types (`pdf`, `docx`, `txt`, `csv`,
  `xlsx`), max size (configurable, default 25MB), content-sniffed (not just
  extension), stored outside the web root with randomized filenames;
  original filename kept only as metadata.
- SQL access exclusively through SQLAlchemy parameterized queries/ORM — no
  string-interpolated SQL.
- Rate limiting on auth and AI endpoints (per-user, per-IP) via a token-bucket
  middleware.

## 6. Audit
- `audit_event` row written for: login, permission changes, document
  delete, agent publish/disable, workflow execution, approval decisions,
  integration credential changes. Includes actor, action, target,
  before/after diff where meaningful.
- Audit log is append-only at the application layer (no `UPDATE`/`DELETE`
  route exists for `audit_event`).

## 7. Secrets & config
- `.env.example` committed with placeholder values only; `.env` gitignored.
- No secret is ever hardcoded in source. CI fails a build that matches a
  basic secret-pattern pre-commit check.

## 8. Threat coverage (tested — see Module 21)
- Unauthorized/unauthenticated access to any `/api/v1/*` route.
- Cross-tenant data access via guessed/enumerated IDs.
- Oversized/invalid-type file upload.
- Malformed or malicious tool-call arguments from the model.
- Workflow retry/approval-rejection paths don't leak partial side effects.
- Missing provider API key → graceful 503 with a clear error, not a crash or
  silent fallback to fabricated output.
