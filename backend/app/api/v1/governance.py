from sqlalchemy import func, select
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import RequestContext, require_permission
from app.models.agent import Agent, AgentExecution
from app.models.audit import AuditEvent
from app.models.governance import ModelUsage
from app.models.workflow import Workflow, WorkflowExecution
from app.repositories.base import TenantScopedRepository
from app.schemas.governance import AuditEventOut, ModelUsageOut, UsageSummary

router = APIRouter(prefix="/governance", tags=["governance"])


class ModelUsageRepo(TenantScopedRepository[ModelUsage]):
    model = ModelUsage


class AuditEventRepo(TenantScopedRepository[AuditEvent]):
    model = AuditEvent


@router.get("/usage", response_model=list[UsageSummary])
async def usage(
    group_by: str = Query("model", pattern="^(model|day)$"),
    ctx: RequestContext = Depends(require_permission("governance.read")),
    db: AsyncSession = Depends(get_db),
):
    group_col = ModelUsage.model if group_by == "model" else func.date(ModelUsage.created_at)
    rows = (
        await db.execute(
            select(
                group_col,
                func.count(),
                func.coalesce(func.sum(ModelUsage.input_tokens), 0),
                func.coalesce(func.sum(ModelUsage.output_tokens), 0),
                func.sum(ModelUsage.estimated_cost_usd),
            )
            .where(ModelUsage.organization_id == ctx.organization_id)
            .group_by(group_col)
        )
    ).all()
    return [
        UsageSummary(
            group=str(group_value),
            request_count=count,
            total_input_tokens=int(input_tokens),
            total_output_tokens=int(output_tokens),
            total_estimated_cost_usd=float(cost) if cost is not None else None,
        )
        for group_value, count, input_tokens, output_tokens, cost in rows
    ]


@router.get("/audit-events", response_model=list[AuditEventOut])
async def audit_events(ctx: RequestContext = Depends(require_permission("governance.read")), db: AsyncSession = Depends(get_db)):
    return await AuditEventRepo(db, ctx.organization_id).list(limit=200)


@router.get("/agent-executions")
async def agent_executions(ctx: RequestContext = Depends(require_permission("governance.read")), db: AsyncSession = Depends(get_db)):
    # tenant-scoped via join to Agent, since AgentExecution has no organization_id of its own
    rows = (
        await db.execute(
            select(AgentExecution).join(Agent, Agent.id == AgentExecution.agent_id).where(
                Agent.organization_id == ctx.organization_id
            ).limit(200)
        )
    ).scalars().all()
    return [
        {
            "id": str(r.id),
            "agent_id": str(r.agent_id),
            "duration_ms": r.duration_ms,
            "error": r.error,
            "approval_status": r.approval_status,
        }
        for r in rows
    ]


@router.get("/workflow-executions")
async def workflow_executions(ctx: RequestContext = Depends(require_permission("governance.read")), db: AsyncSession = Depends(get_db)):
    # tenant-scoped via join to Workflow, since WorkflowExecution has no organization_id of its own
    rows = (
        await db.execute(
            select(WorkflowExecution).join(Workflow, Workflow.id == WorkflowExecution.workflow_id).where(
                Workflow.organization_id == ctx.organization_id
            ).limit(200)
        )
    ).scalars().all()
    return [{"id": str(r.id), "workflow_id": str(r.workflow_id), "status": r.status} for r in rows]
