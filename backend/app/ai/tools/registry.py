"""Server-side AI tool registry.

Every tool here is invoked only from within the authenticated request
context (app/core/deps.py RequestContext). The model never gets direct DB
access — it gets back only what these functions choose to return, and every
call is permission-checked and audit-logged before execution.
See SECURITY_DESIGN.md §4.
"""

import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any, Awaitable, Callable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.providers.base import ToolDefinition
from app.core.deps import RequestContext
from app.models.audit import AuditEvent
from app.models.operations import Incident
from app.models.workflow import ApprovalRequest, Workflow, WorkflowExecution
from app.services import executive_service
from app.services.finance_tools import get_budget_variance_data, get_financial_summary_data

ToolFn = Callable[[AsyncSession, RequestContext, dict[str, Any]], Awaitable[dict[str, Any]]]

# tools that only read data
READ_ONLY_TOOLS = {
    "get_company_overview",
    "get_department_metrics",
    "get_financial_summary",
    "get_budget_variance",
    "get_operational_exceptions",
    "search_company_documents",
    "get_workflow_status",
}
# tools that take a consequential action and therefore either execute a
# clearly-scoped, non-destructive side effect (create_business_report) or
# must create an approval request rather than act directly
CONSEQUENTIAL_TOOLS = {"create_business_report", "create_approval_request"}

REQUIRED_PERMISSION = {
    "get_company_overview": "executive.read",
    "get_department_metrics": "operations.read",
    "get_financial_summary": "finance.read",
    "get_budget_variance": "finance.read",
    "get_operational_exceptions": "operations.read",
    "search_company_documents": "knowledge.read",
    "create_business_report": "reports.write",
    "create_approval_request": "workflows.approve",
    "get_workflow_status": "workflows.read",
}


async def _tool_get_company_overview(db: AsyncSession, ctx: RequestContext, args: dict[str, Any]) -> dict[str, Any]:
    period_end = date.today()
    period_start = period_end - timedelta(days=int(args.get("days", 90)))
    overview = await executive_service.get_overview(db, ctx.organization_id, period_start, period_end)
    return overview.model_dump(mode="json")


async def _tool_get_department_metrics(db: AsyncSession, ctx: RequestContext, args: dict[str, Any]) -> dict[str, Any]:
    dept_id = uuid.UUID(args["department_id"]) if args.get("department_id") else None
    period_end = date.today()
    period_start = period_end - timedelta(days=int(args.get("days", 90)))
    overview = await executive_service.get_overview(db, ctx.organization_id, period_start, period_end, dept_id)
    return overview.model_dump(mode="json")


async def _tool_get_financial_summary(db: AsyncSession, ctx: RequestContext, args: dict[str, Any]) -> dict[str, Any]:
    return await get_financial_summary_data(db, ctx.organization_id, args.get("period_start"), args.get("period_end"))


async def _tool_get_budget_variance(db: AsyncSession, ctx: RequestContext, args: dict[str, Any]) -> dict[str, Any]:
    return await get_budget_variance_data(db, ctx.organization_id, args["period_start"], args["period_end"])


async def _tool_get_operational_exceptions(db: AsyncSession, ctx: RequestContext, args: dict[str, Any]) -> dict[str, Any]:
    rows = (
        await db.execute(
            select(Incident).where(Incident.organization_id == ctx.organization_id, Incident.status == "open")
        )
    ).scalars().all()
    return {"open_incidents": [{"id": str(i.id), "title": i.title, "severity": i.severity} for i in rows]}


async def _tool_search_company_documents(db: AsyncSession, ctx: RequestContext, args: dict[str, Any]) -> dict[str, Any]:
    from app.services.knowledge_service import search_chunks

    results = await search_chunks(db, ctx.organization_id, args["query"], limit=int(args.get("limit", 5)))
    return {
        "results": [
            {"document_id": str(r.document_id), "chunk_id": str(r.id), "content": r.content, "score": score}
            for r, score in results
        ]
    }


async def _tool_create_business_report(db: AsyncSession, ctx: RequestContext, args: dict[str, Any]) -> dict[str, Any]:
    from app.services.report_service import generate_report

    report = await generate_report(db, ctx, args["template_name"], args.get("parameters", {}))
    return {"report_id": str(report.id), "source_refs": report.source_refs}


async def _tool_create_approval_request(db: AsyncSession, ctx: RequestContext, args: dict[str, Any]) -> dict[str, Any]:
    approval = ApprovalRequest(
        organization_id=ctx.organization_id,
        type=args.get("type", "agent_action"),
        target_type=args["target_type"],
        target_id=args["target_id"],
        requested_by=ctx.user.id,
        reason=args.get("reason"),
    )
    db.add(approval)
    db.add(
        AuditEvent(
            organization_id=ctx.organization_id,
            actor_user_id=ctx.user.id,
            action="approval.requested",
            target_type=args["target_type"],
            target_id=args["target_id"],
        )
    )
    await db.flush()
    return {"approval_id": str(approval.id), "status": approval.status}


async def _tool_get_workflow_status(db: AsyncSession, ctx: RequestContext, args: dict[str, Any]) -> dict[str, Any]:
    execution = (
        await db.execute(select(WorkflowExecution).where(WorkflowExecution.id == uuid.UUID(args["execution_id"])))
    ).scalar_one_or_none()
    if execution is None:
        return {"found": False}
    return {
        "found": True,
        "status": execution.status,
        "current_step_id": execution.current_step_id,
        "steps": execution.steps,
    }


@dataclass
class ToolSpec:
    definition: ToolDefinition
    fn: ToolFn


_REGISTRY: dict[str, ToolSpec] = {
    "get_company_overview": ToolSpec(
        ToolDefinition(
            "get_company_overview",
            "Get the organization's executive overview (revenue, expense, profit, budget, risks, approvals) for the last N days.",
            {"type": "object", "properties": {"days": {"type": "integer", "default": 90}}},
        ),
        _tool_get_company_overview,
    ),
    "get_department_metrics": ToolSpec(
        ToolDefinition(
            "get_department_metrics",
            "Get executive-style metrics scoped to one department.",
            {
                "type": "object",
                "properties": {"department_id": {"type": "string"}, "days": {"type": "integer", "default": 90}},
                "required": ["department_id"],
            },
        ),
        _tool_get_department_metrics,
    ),
    "get_financial_summary": ToolSpec(
        ToolDefinition(
            "get_financial_summary",
            "Get a revenue/expense summary for a date range (ISO dates).",
            {
                "type": "object",
                "properties": {"period_start": {"type": "string"}, "period_end": {"type": "string"}},
            },
        ),
        _tool_get_financial_summary,
    ),
    "get_budget_variance": ToolSpec(
        ToolDefinition(
            "get_budget_variance",
            "Get budget-vs-actual variance by category for a date range (ISO dates).",
            {
                "type": "object",
                "properties": {"period_start": {"type": "string"}, "period_end": {"type": "string"}},
                "required": ["period_start", "period_end"],
            },
        ),
        _tool_get_budget_variance,
    ),
    "get_operational_exceptions": ToolSpec(
        ToolDefinition(
            "get_operational_exceptions", "List currently open operational incidents/exceptions.", {"type": "object", "properties": {}}
        ),
        _tool_get_operational_exceptions,
    ),
    "search_company_documents": ToolSpec(
        ToolDefinition(
            "search_company_documents",
            "Semantic search over the organization's corporate knowledge documents.",
            {
                "type": "object",
                "properties": {"query": {"type": "string"}, "limit": {"type": "integer", "default": 5}},
                "required": ["query"],
            },
        ),
        _tool_search_company_documents,
    ),
    "create_business_report": ToolSpec(
        ToolDefinition(
            "create_business_report",
            "Generate a business report from a named template with parameters.",
            {
                "type": "object",
                "properties": {"template_name": {"type": "string"}, "parameters": {"type": "object"}},
                "required": ["template_name"],
            },
        ),
        _tool_create_business_report,
    ),
    "create_approval_request": ToolSpec(
        ToolDefinition(
            "create_approval_request",
            "Create a pending approval request for a consequential action — never executes the action itself.",
            {
                "type": "object",
                "properties": {
                    "type": {"type": "string"},
                    "target_type": {"type": "string"},
                    "target_id": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": ["target_type", "target_id"],
            },
        ),
        _tool_create_approval_request,
    ),
    "get_workflow_status": ToolSpec(
        ToolDefinition(
            "get_workflow_status",
            "Get the status and step history of a workflow execution.",
            {"type": "object", "properties": {"execution_id": {"type": "string"}}, "required": ["execution_id"]},
        ),
        _tool_get_workflow_status,
    ),
}


def all_tool_definitions() -> list[ToolDefinition]:
    return [spec.definition for spec in _REGISTRY.values()]


def tool_definitions_for(codes: list[str]) -> list[ToolDefinition]:
    return [_REGISTRY[c].definition for c in codes if c in _REGISTRY]


class ToolPermissionError(Exception):
    pass


class UnknownToolError(Exception):
    pass


async def execute_tool(
    db: AsyncSession, ctx: RequestContext, name: str, args: dict[str, Any]
) -> dict[str, Any]:
    """Validates permission, runs the tool, writes an audit event. The caller
    (conversation/agent runtime) is responsible for recording model_usage."""
    spec = _REGISTRY.get(name)
    if spec is None:
        raise UnknownToolError(f"Unknown tool: {name}")

    required = REQUIRED_PERMISSION[name]
    if not (ctx.is_super_admin or required in ctx.permission_codes):
        raise ToolPermissionError(f"User lacks permission '{required}' required for tool '{name}'")

    result = await spec.fn(db, ctx, args)

    db.add(
        AuditEvent(
            organization_id=ctx.organization_id,
            actor_user_id=ctx.user.id,
            action=f"tool.{name}",
            target_type="tool_call",
            target_id=name,
            metadata_json={"args": args},
        )
    )
    await db.flush()
    return result
