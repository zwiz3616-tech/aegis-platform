from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import RequestContext, require_permission
from app.models.risk import ComplianceTask, Risk
from app.repositories.base import TenantScopedRepository
from app.schemas.risk import ComplianceTaskCreate, ComplianceTaskOut, RiskCreate, RiskOut

router = APIRouter(tags=["risk"])


class RiskRepo(TenantScopedRepository[Risk]):
    model = Risk


class ComplianceTaskRepo(TenantScopedRepository[ComplianceTask]):
    model = ComplianceTask


@router.get("/risks", response_model=list[RiskOut])
async def list_risks(ctx: RequestContext = Depends(require_permission("risk.read")), db: AsyncSession = Depends(get_db)):
    return await RiskRepo(db, ctx.organization_id).list(limit=500)


@router.post("/risks", response_model=RiskOut, status_code=201)
async def create_risk(
    payload: RiskCreate,
    ctx: RequestContext = Depends(require_permission("risk.write")),
    db: AsyncSession = Depends(get_db),
):
    risk = Risk(**payload.model_dump())
    risk.score = risk.likelihood * risk.impact  # deterministic, configurable scoring rule (see SECURITY_DESIGN.md)
    await RiskRepo(db, ctx.organization_id).add(risk)
    await db.commit()
    return risk


@router.get("/compliance-tasks", response_model=list[ComplianceTaskOut])
async def list_compliance_tasks(
    ctx: RequestContext = Depends(require_permission("risk.read")), db: AsyncSession = Depends(get_db)
):
    return await ComplianceTaskRepo(db, ctx.organization_id).list(limit=500)


@router.post("/compliance-tasks", response_model=ComplianceTaskOut, status_code=201)
async def create_compliance_task(
    payload: ComplianceTaskCreate,
    ctx: RequestContext = Depends(require_permission("risk.write")),
    db: AsyncSession = Depends(get_db),
):
    task = ComplianceTask(**payload.model_dump(), status="open")
    await ComplianceTaskRepo(db, ctx.organization_id).add(task)
    await db.commit()
    return task
