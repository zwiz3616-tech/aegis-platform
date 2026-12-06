from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import RequestContext
from app.models.report import Report, ReportTemplate
from app.services import executive_service
from app.services.finance_tools import get_budget_variance_data, get_financial_summary_data


async def generate_report(
    db: AsyncSession, ctx: RequestContext, template_name: str, parameters: dict
) -> Report:
    template = (
        await db.execute(
            select(ReportTemplate).where(
                ReportTemplate.name == template_name,
                (ReportTemplate.organization_id == ctx.organization_id) | (ReportTemplate.organization_id.is_(None)),
            )
        )
    ).scalar_one_or_none()
    if template is None:
        raise ValueError(f"Unknown report template: {template_name}")
    return await generate_report_from_template(db, ctx, template, parameters)


async def generate_report_by_id(db: AsyncSession, ctx: RequestContext, template_id, parameters: dict) -> Report:
    template = (
        await db.execute(select(ReportTemplate).where(ReportTemplate.id == template_id))
    ).scalar_one_or_none()
    if template is None:
        raise ValueError("Unknown report template id")
    return await generate_report_from_template(db, ctx, template, parameters)


async def generate_report_from_template(
    db: AsyncSession, ctx: RequestContext, template: ReportTemplate, parameters: dict
) -> Report:
    period_end = date.today()
    period_start = period_end - timedelta(days=int(parameters.get("days", 90)))
    source_refs: list[str] = []

    if template.module == "executive":
        data = (await executive_service.get_overview(db, ctx.organization_id, period_start, period_end)).model_dump(
            mode="json"
        )
        source_refs = ["financial_records", "budgets", "risks", "approval_requests", "incidents"]
    elif template.module == "finance":
        data = await get_financial_summary_data(db, ctx.organization_id, period_start.isoformat(), period_end.isoformat())
        source_refs = ["financial_records"]
    elif template.module == "operations":
        data = await get_budget_variance_data(db, ctx.organization_id, period_start.isoformat(), period_end.isoformat())
        source_refs = ["budgets", "financial_records"]
    else:
        data = {}

    report = Report(
        organization_id=ctx.organization_id,
        template_id=template.id,
        generated_by=ctx.user.id,
        parameters={**parameters, "data": data},
        source_refs=source_refs,
    )
    db.add(report)
    await db.flush()
    return report
