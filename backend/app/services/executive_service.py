import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.finance import Budget, FinancialRecord
from app.models.operations import Incident
from app.models.risk import Risk
from app.models.workflow import ApprovalRequest
from app.schemas.executive import ExecutiveOverview


async def get_overview(
    db: AsyncSession,
    organization_id: uuid.UUID,
    period_start: date,
    period_end: date,
    department_id: uuid.UUID | None = None,
) -> ExecutiveOverview:
    """All figures computed deterministically in SQL from real rows — never
    estimated or invented. See SYSTEM_ARCHITECTURE.md §5-6 for the split
    between actual metrics and AI-generated interpretation."""

    fin_filter = [
        FinancialRecord.organization_id == organization_id,
        FinancialRecord.record_date >= period_start,
        FinancialRecord.record_date <= period_end,
    ]
    if department_id:
        fin_filter.append(FinancialRecord.department_id == department_id)

    revenue = (
        await db.execute(
            select(func.coalesce(func.sum(FinancialRecord.amount), 0)).where(
                *fin_filter, FinancialRecord.category == "revenue"
            )
        )
    ).scalar_one()
    expense = (
        await db.execute(
            select(func.coalesce(func.sum(FinancialRecord.amount), 0)).where(
                *fin_filter, FinancialRecord.category == "expense"
            )
        )
    ).scalar_one()
    revenue = float(revenue)
    expense = float(expense)
    profit = revenue - expense
    margin_pct = (profit / revenue * 100) if revenue else None

    is_demo = (
        await db.execute(
            select(func.bool_or(FinancialRecord.is_demo_data)).where(*fin_filter)
        )
    ).scalar_one() or False

    budget_filter = [
        Budget.organization_id == organization_id,
        Budget.period_start <= period_end,
        Budget.period_end >= period_start,
    ]
    if department_id:
        budget_filter.append(Budget.department_id == department_id)
    budget_planned = float(
        (
            await db.execute(select(func.coalesce(func.sum(Budget.planned_amount), 0)).where(*budget_filter))
        ).scalar_one()
    )
    budget_variance_pct = ((expense - budget_planned) / budget_planned * 100) if budget_planned else None

    open_risks = (
        await db.execute(
            select(func.count())
            .select_from(Risk)
            .where(Risk.organization_id == organization_id, Risk.status == "open")
        )
    ).scalar_one()

    outstanding_approvals = (
        await db.execute(
            select(func.count())
            .select_from(ApprovalRequest)
            .where(ApprovalRequest.organization_id == organization_id, ApprovalRequest.status == "pending")
        )
    ).scalar_one()

    open_incidents = (
        await db.execute(
            select(func.count())
            .select_from(Incident)
            .where(Incident.organization_id == organization_id, Incident.status == "open")
        )
    ).scalar_one()

    return ExecutiveOverview(
        period_start=period_start,
        period_end=period_end,
        total_revenue=revenue,
        total_expense=expense,
        profit=profit,
        margin_pct=margin_pct,
        budget_planned=budget_planned,
        budget_actual=expense,
        budget_variance_pct=budget_variance_pct,
        open_risks=open_risks,
        outstanding_approvals=outstanding_approvals,
        open_incidents=open_incidents,
        is_demo_data=is_demo,
    )
