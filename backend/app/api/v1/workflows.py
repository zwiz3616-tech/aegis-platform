import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import RequestContext, require_permission
from app.models.workflow import ApprovalRequest, Workflow, WorkflowExecution, WorkflowVersion
from app.repositories.base import TenantScopedRepository
from app.schemas.workflow import (
    ApprovalDecisionRequest,
    ApprovalOut,
    WorkflowCreate,
    WorkflowDetailOut,
    WorkflowExecuteRequest,
    WorkflowExecutionOut,
    WorkflowOut,
)
from app.workflows.engine import execute_workflow, resume_after_approval

router = APIRouter(tags=["workflows"])


class WorkflowRepo(TenantScopedRepository[Workflow]):
    model = Workflow


class ApprovalRepo(TenantScopedRepository[ApprovalRequest]):
    model = ApprovalRequest


@router.get("/workflows", response_model=list[WorkflowOut])
async def list_workflows(ctx: RequestContext = Depends(require_permission("workflows.read")), db: AsyncSession = Depends(get_db)):
    return await WorkflowRepo(db, ctx.organization_id).list(limit=200)


@router.post("/workflows", response_model=WorkflowOut, status_code=201)
async def create_workflow(
    payload: WorkflowCreate,
    ctx: RequestContext = Depends(require_permission("workflows.write")),
    db: AsyncSession = Depends(get_db),
):
    workflow = Workflow(name=payload.name, created_by=ctx.user.id, status="draft")
    await WorkflowRepo(db, ctx.organization_id).add(workflow)
    version = WorkflowVersion(workflow_id=workflow.id, version=1, definition=payload.definition, is_current=True)
    db.add(version)
    await db.commit()
    return workflow


@router.patch("/workflows/{workflow_id}", response_model=WorkflowOut)
async def update_workflow(
    workflow_id: uuid.UUID,
    payload: WorkflowCreate,
    ctx: RequestContext = Depends(require_permission("workflows.write")),
    db: AsyncSession = Depends(get_db),
):
    repo = WorkflowRepo(db, ctx.organization_id)
    workflow = await repo.get(workflow_id)
    if workflow is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Workflow not found")
    prev = (
        await db.execute(select(WorkflowVersion).where(WorkflowVersion.workflow_id == workflow_id))
    ).scalars().all()
    next_version_num = max((v.version for v in prev), default=0) + 1
    for v in prev:
        v.is_current = False
    db.add(WorkflowVersion(workflow_id=workflow_id, version=next_version_num, definition=payload.definition, is_current=True))
    workflow.name = payload.name
    await db.commit()
    return workflow


async def _current_version(db: AsyncSession, workflow_id: uuid.UUID) -> WorkflowVersion:
    version = (
        await db.execute(
            select(WorkflowVersion).where(WorkflowVersion.workflow_id == workflow_id, WorkflowVersion.is_current.is_(True))
        )
    ).scalar_one_or_none()
    if version is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No current workflow version")
    return version


@router.get("/workflows/{workflow_id}", response_model=WorkflowDetailOut)
async def get_workflow(
    workflow_id: uuid.UUID,
    ctx: RequestContext = Depends(require_permission("workflows.read")),
    db: AsyncSession = Depends(get_db),
):
    workflow = await WorkflowRepo(db, ctx.organization_id).get(workflow_id)
    if workflow is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Workflow not found")
    version = await _current_version(db, workflow_id)
    return WorkflowDetailOut(
        id=workflow.id, name=workflow.name, status=workflow.status, definition=version.definition, version=version.version
    )


@router.post("/workflows/{workflow_id}/activate", response_model=WorkflowOut)
async def activate_workflow(
    workflow_id: uuid.UUID,
    ctx: RequestContext = Depends(require_permission("workflows.write")),
    db: AsyncSession = Depends(get_db),
):
    workflow = await WorkflowRepo(db, ctx.organization_id).get(workflow_id)
    if workflow is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Workflow not found")
    workflow.status = "active"
    await db.commit()
    return workflow


@router.post("/workflows/{workflow_id}/execute", response_model=WorkflowExecutionOut)
async def execute(
    workflow_id: uuid.UUID,
    payload: WorkflowExecuteRequest,
    ctx: RequestContext = Depends(require_permission("workflows.execute")),
    db: AsyncSession = Depends(get_db),
):
    workflow = await WorkflowRepo(db, ctx.organization_id).get(workflow_id)
    if workflow is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Workflow not found")
    version = await _current_version(db, workflow_id)
    return await execute_workflow(db, ctx, workflow_id, version, payload.input_context)


@router.get("/workflows/{workflow_id}/executions", response_model=list[WorkflowExecutionOut])
async def list_executions(
    workflow_id: uuid.UUID,
    ctx: RequestContext = Depends(require_permission("workflows.read")),
    db: AsyncSession = Depends(get_db),
):
    workflow = await WorkflowRepo(db, ctx.organization_id).get(workflow_id)
    if workflow is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Workflow not found")
    rows = (
        await db.execute(select(WorkflowExecution).where(WorkflowExecution.workflow_id == workflow_id))
    ).scalars().all()
    return rows


async def _get_scoped_execution(db: AsyncSession, ctx: RequestContext, execution_id: uuid.UUID) -> WorkflowExecution:
    execution = (
        await db.execute(
            select(WorkflowExecution)
            .join(Workflow, Workflow.id == WorkflowExecution.workflow_id)
            .where(WorkflowExecution.id == execution_id, Workflow.organization_id == ctx.organization_id)
        )
    ).scalar_one_or_none()
    if execution is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Execution not found")
    return execution


@router.get("/workflows/executions/{execution_id}", response_model=WorkflowExecutionOut)
async def get_execution(
    execution_id: uuid.UUID,
    ctx: RequestContext = Depends(require_permission("workflows.read")),
    db: AsyncSession = Depends(get_db),
):
    return await _get_scoped_execution(db, ctx, execution_id)


@router.post("/workflows/executions/{execution_id}/retry", response_model=WorkflowExecutionOut)
async def retry_execution(
    execution_id: uuid.UUID,
    ctx: RequestContext = Depends(require_permission("workflows.execute")),
    db: AsyncSession = Depends(get_db),
):
    execution = await _get_scoped_execution(db, ctx, execution_id)
    if execution.status != "failed":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Only failed executions can be retried")
    version = await _current_version(db, execution.workflow_id)
    return await execute_workflow(db, ctx, execution.workflow_id, version, {})


@router.post("/approvals/{approval_id}/decide", response_model=ApprovalOut)
async def decide_approval(
    approval_id: uuid.UUID,
    payload: ApprovalDecisionRequest,
    ctx: RequestContext = Depends(require_permission("workflows.approve")),
    db: AsyncSession = Depends(get_db),
):
    approval = await ApprovalRepo(db, ctx.organization_id).get(approval_id)
    if approval is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Approval not found")
    if approval.status != "pending":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Approval already decided")
    if payload.decision not in ("approve", "reject"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "decision must be 'approve' or 'reject'")

    approval.status = "approved" if payload.decision == "approve" else "rejected"
    approval.decided_by = ctx.user.id
    approval.decided_at = datetime.now(timezone.utc)
    approval.reason = payload.reason
    await db.flush()

    if approval.target_type == "workflow_execution":
        execution = (
            await db.execute(select(WorkflowExecution).where(WorkflowExecution.id == uuid.UUID(approval.target_id)))
        ).scalar_one_or_none()
        if execution is not None:
            version = await _current_version(db, execution.workflow_id)
            await resume_after_approval(db, ctx, execution, version, approval.status == "approved")

    await db.commit()
    return approval
