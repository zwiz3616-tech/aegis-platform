import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.finance import Budget, FinancialRecord


async def get_financial_summary_data(
    db: AsyncSession, organization_id: uuid.UUID, period_start: str | None, period_end: str | None
) -> dict:
    filters = [FinancialRecord.organization_id == organization_id]
    if period_start:
        filters.append(FinancialRecord.record_date >= date.fromisoformat(period_start))
    if period_end:
        filters.append(FinancialRecord.record_date <= date.fromisoformat(period_end))

    rows = (
        await db.execute(
            select(FinancialRecord.category, func.sum(FinancialRecord.amount)).where(*filters).group_by(
                FinancialRecord.category
            )
        )
    ).all()
    totals = {category: float(total) for category, total in rows}
    revenue = totals.get("revenue", 0.0)
    expense = totals.get("expense", 0.0)
    return {"revenue": revenue, "expense": expense, "profit": revenue - expense}


async def get_budget_variance_data(db: AsyncSession, organization_id: uuid.UUID, period_start: str, period_end: str) -> dict:
    start = date.fromisoformat(period_start)
    end = date.fromisoformat(period_end)

    planned_rows = (
        await db.execute(
            select(Budget.category, func.sum(Budget.planned_amount)).where(
                Budget.organization_id == organization_id, Budget.period_start <= end, Budget.period_end >= start
            ).group_by(Budget.category)
        )
    ).all()
    actual_rows = (
        await db.execute(
            select(FinancialRecord.category, func.sum(FinancialRecord.amount)).where(
                FinancialRecord.organization_id == organization_id,
                FinancialRecord.record_date >= start,
                FinancialRecord.record_date <= end,
            ).group_by(FinancialRecord.category)
        )
    ).all()
    actuals = {c: float(a) for c, a in actual_rows}
    items = []
    for category, planned in planned_rows:
        planned = float(planned)
        actual = actuals.get(category, 0.0)
        items.append(
            {
                "category": category,
                "planned": planned,
                "actual": actual,
                "variance": actual - planned,
                "variance_pct": ((actual - planned) / planned * 100) if planned else None,
            }
        )
    return {"items": items}
