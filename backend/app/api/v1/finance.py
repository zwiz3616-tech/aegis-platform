from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import RequestContext, require_permission
from app.models.finance import Budget, FinancialRecord
from app.repositories.base import TenantScopedRepository
from app.schemas.finance import BudgetCreate, BudgetOut, FinancialRecordCreate, FinancialRecordOut, VarianceItem

router = APIRouter(prefix="/finance", tags=["finance"])


class FinancialRecordRepo(TenantScopedRepository[FinancialRecord]):
    model = FinancialRecord


class BudgetRepo(TenantScopedRepository[Budget]):
    model = Budget


@router.get("/records", response_model=list[FinancialRecordOut])
async def list_records(
    ctx: RequestContext = Depends(require_permission("finance.read")),
    db: AsyncSession = Depends(get_db),
):
    return await FinancialRecordRepo(db, ctx.organization_id).list(limit=500)


@router.post("/records", response_model=FinancialRecordOut, status_code=201)
async def create_record(
    payload: FinancialRecordCreate,
    ctx: RequestContext = Depends(require_permission("finance.write")),
    db: AsyncSession = Depends(get_db),
):
    record = FinancialRecord(**payload.model_dump())
    await FinancialRecordRepo(db, ctx.organization_id).add(record)
    await db.commit()
    return record


@router.get("/budgets", response_model=list[BudgetOut])
async def list_budgets(
    ctx: RequestContext = Depends(require_permission("finance.read")),
    db: AsyncSession = Depends(get_db),
):
    return await BudgetRepo(db, ctx.organization_id).list(limit=500)


@router.post("/budgets", response_model=BudgetOut, status_code=201)
async def create_budget(
    payload: BudgetCreate,
    ctx: RequestContext = Depends(require_permission("finance.write")),
    db: AsyncSession = Depends(get_db),
):
    budget = Budget(**payload.model_dump())
    await BudgetRepo(db, ctx.organization_id).add(budget)
    await db.commit()
    return budget


@router.get("/variance", response_model=list[VarianceItem])
async def variance(
    period_start: date = Query(...),
    period_end: date = Query(...),
    ctx: RequestContext = Depends(require_permission("finance.read")),
    db: AsyncSession = Depends(get_db),
):
    planned_rows = (
        await db.execute(
            select(Budget.category, func.sum(Budget.planned_amount))
            .where(
                Budget.organization_id == ctx.organization_id,
                Budget.period_start <= period_end,
                Budget.period_end >= period_start,
            )
            .group_by(Budget.category)
        )
    ).all()
    actual_rows = (
        await db.execute(
            select(FinancialRecord.category, func.sum(FinancialRecord.amount))
            .where(
                FinancialRecord.organization_id == ctx.organization_id,
                FinancialRecord.record_date >= period_start,
                FinancialRecord.record_date <= period_end,
            )
            .group_by(FinancialRecord.category)
        )
    ).all()
    actuals = {c: float(a) for c, a in actual_rows}
    results = []
    for category, planned in planned_rows:
        planned = float(planned)
        actual = actuals.get(category, 0.0)
        variance_amount = actual - planned
        variance_pct = (variance_amount / planned * 100) if planned else None
        results.append(
            VarianceItem(
                category=category,
                planned_amount=planned,
                actual_amount=actual,
                variance_amount=variance_amount,
                variance_pct=variance_pct,
            )
        )
    return results
