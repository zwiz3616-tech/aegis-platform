# AEGIS — API Specification (v1)

Base path: `/api/v1`. All responses JSON. Auth via `Authorization: Bearer
<access_token>`. Errors use a consistent envelope:
```json
{ "error": { "code": "string", "message": "string", "details": {} } }
```

## auth
- `POST /auth/register-organization` — creates org + first org_admin user (controlled onboarding, not open signup)
- `POST /auth/login` → `{access_token, refresh_token, user}`
- `POST /auth/refresh`
- `POST /auth/logout`
- `GET /auth/me`

## organizations
- `GET /organizations/current`
- `PATCH /organizations/current` (org_admin)

## users
- `GET /users` (paginated, org-scoped)
- `POST /users` (invite, org_admin)
- `PATCH /users/{id}`
- `DELETE /users/{id}` (deactivate, not hard delete)

## departments
- `GET /departments`, `POST /departments`, `PATCH /departments/{id}`

## executive
- `GET /executive/overview?date_from&date_to&department_id&business_unit_id`
  → revenue, expense, profitability, budget performance, open risks,
  outstanding approvals, recent activity (all computed server-side)
- `GET /executive/briefing` → AI-generated summary, explicitly labeled
  `"type": "ai_generated_interpretation"` with `source_refs`

## finance
- `GET/POST /finance/records`, `GET/POST /finance/budgets`
- `GET /finance/variance?period=...`
- `POST /finance/import` (CSV), `GET /finance/export` (CSV)

## operations
- `GET/POST /operations/kpis`
- `GET/POST /operations/tasks`
- `GET /operations/incidents`
- `GET/POST /operations/exception-rules`

## knowledge
- `GET /knowledge/collections`, `POST /knowledge/collections`
- `POST /knowledge/documents` (multipart upload)
- `GET /knowledge/documents/{id}` (status, metadata)
- `DELETE /knowledge/documents/{id}`
- `POST /knowledge/search` `{query, collection_ids}` → chunks + scores
- `POST /knowledge/reindex/{document_id}`

## conversations
- `GET /conversations`, `POST /conversations`
- `GET /conversations/{id}/messages`
- `POST /conversations/{id}/messages` (SSE streaming response)

## agents
- `GET/POST /agents`, `PATCH /agents/{id}`, `POST /agents/{id}/publish`
- `POST /agents/{id}/test` (sandboxed run, not persisted as a real execution)
- `POST /agents/{id}/run` → creates `agent_executions` row, streams steps
- `GET /agents/{id}/executions`

## workflows
- `GET/POST /workflows`, `PATCH /workflows/{id}` (new version)
- `POST /workflows/{id}/execute`
- `GET /workflows/{id}/executions`, `GET /workflows/executions/{id}`
- `POST /workflows/executions/{id}/retry`
- `POST /approvals/{id}/decide` `{decision: approve|reject, reason}`

## risks
- `GET/POST /risks`, `PATCH /risks/{id}`
- `GET/POST /compliance-tasks`
- `GET /policies`, `POST /policies`

## reports
- `GET /report-templates`
- `POST /reports` `{template_id, parameters}` → generates, returns `source_refs`
- `GET /reports/{id}/export?format=pdf|csv`

## integrations
- `GET /integrations`, `POST /integrations`, `POST /integrations/{id}/test`

## governance
- `GET /governance/usage?group_by=model|org|day`
- `GET /governance/audit-events`
- `GET /governance/agent-executions`, `GET /governance/workflow-executions`

## Tool registry (internal, invoked by Claude via `/conversations` and
`/agents/{id}/run`, never called directly by the frontend)
`get_company_overview`, `get_department_metrics`, `get_financial_summary`,
`get_budget_variance`, `get_operational_exceptions`,
`search_company_documents`, `create_business_report`,
`create_approval_request`, `get_workflow_status`. Each has a Pydantic
argument schema validated server-side before execution; see
`backend/app/ai/tools/registry.py`.

Full OpenAPI schema is generated automatically by FastAPI at
`/api/v1/openapi.json` once the backend is running.
