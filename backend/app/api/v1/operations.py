from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import RequestContext, require_permission
from app.models.operations import ExceptionRule, Incident, OperationalKPI, Task
from app.repositories.base import TenantScopedRepository
from app.schemas.operations import (
    ExceptionRuleCreate,
    ExceptionRuleOut,
    IncidentOut,
    KPICreate,
    KPIOut,
    TaskCreate,
    TaskOut,
)
from app.services.exception_engine import evaluate_rules

router = APIRouter(prefix="/operations", tags=["operations"])


class KPIRepo(TenantScopedRepository[OperationalKPI]):
    model = OperationalKPI


class TaskRepo(TenantScopedRepository[Task]):
    model = Task


class RuleRepo(TenantScopedRepository[ExceptionRule]):
    model = ExceptionRule


class IncidentRepo(TenantScopedRepository[Incident]):
    model = Incident


@router.get("/kpis", response_model=list[KPIOut])
async def list_kpis(ctx: RequestContext = Depends(require_permission("operations.read")), db: AsyncSession = Depends(get_db)):
    return await KPIRepo(db, ctx.organization_id).list(limit=500)


@router.post("/kpis", response_model=KPIOut, status_code=201)
async def create_kpi(
    payload: KPICreate,
    ctx: RequestContext = Depends(require_permission("operations.write")),
    db: AsyncSession = Depends(get_db),
):
    kpi = OperationalKPI(**payload.model_dump())
    await KPIRepo(db, ctx.organization_id).add(kpi)
    await evaluate_rules(db, ctx.organization_id)
    await db.commit()
    return kpi


@router.get("/tasks", response_model=list[TaskOut])
async def list_tasks(ctx: RequestContext = Depends(require_permission("operations.read")), db: AsyncSession = Depends(get_db)):
    return await TaskRepo(db, ctx.organization_id).list(limit=500)


@router.post("/tasks", response_model=TaskOut, status_code=201)
async def create_task(
    payload: TaskCreate,
    ctx: RequestContext = Depends(require_permission("operations.write")),
    db: AsyncSession = Depends(get_db),
):
    task = Task(**payload.model_dump())
    await TaskRepo(db, ctx.organization_id).add(task)
    await db.commit()
    return task


@router.get("/incidents", response_model=list[IncidentOut])
async def list_incidents(ctx: RequestContext = Depends(require_permission("operations.read")), db: AsyncSession = Depends(get_db)):
    return await IncidentRepo(db, ctx.organization_id).list(limit=500)


@router.get("/exception-rules", response_model=list[ExceptionRuleOut])
async def list_rules(ctx: RequestContext = Depends(require_permission("operations.read")), db: AsyncSession = Depends(get_db)):
    return await RuleRepo(db, ctx.organization_id).list(limit=500)


@router.post("/exception-rules", response_model=ExceptionRuleOut, status_code=201)
async def create_rule(
    payload: ExceptionRuleCreate,
    ctx: RequestContext = Depends(require_permission("operations.write")),
    db: AsyncSession = Depends(get_db),
):
    rule = ExceptionRule(**payload.model_dump())
    await RuleRepo(db, ctx.organization_id).add(rule)
    await db.commit()
    return rule
