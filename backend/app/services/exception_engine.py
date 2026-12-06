"""Rule-based operational exception detection — explicit, configurable rules
only. No ML/heuristic guessing; see PRODUCT_REQUIREMENTS.md §7/MODULE FOUR."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.operations import ExceptionRule, Incident, OperationalKPI

OPERATORS = {
    "lt": lambda actual, threshold: actual < threshold,
    "gt": lambda actual, threshold: actual > threshold,
    "eq": lambda actual, threshold: actual == threshold,
}


async def evaluate_rules(db: AsyncSession, organization_id) -> list[Incident]:
    rules = (
        await db.execute(
            select(ExceptionRule).where(
                ExceptionRule.organization_id == organization_id, ExceptionRule.is_active.is_(True)
            )
        )
    ).scalars().all()
    kpis = (
        await db.execute(select(OperationalKPI).where(OperationalKPI.organization_id == organization_id))
    ).scalars().all()

    created: list[Incident] = []
    for rule in rules:
        check = OPERATORS[rule.operator]
        for kpi in kpis:
            if kpi.name != rule.metric:
                continue
            if check(kpi.actual_value, rule.threshold):
                existing = (
                    await db.execute(
                        select(Incident).where(
                            Incident.organization_id == organization_id,
                            Incident.rule_id == rule.id,
                            Incident.department_id == kpi.department_id,
                            Incident.status == "open",
                        )
                    )
                ).scalar_one_or_none()
                if existing is not None:
                    continue
                incident = Incident(
                    organization_id=organization_id,
                    department_id=kpi.department_id,
                    rule_id=rule.id,
                    title=f"{kpi.name} breached rule '{rule.name}' ({kpi.actual_value} {rule.operator} {rule.threshold})",
                    severity="high" if rule.operator == "lt" else "medium",
                    status="open",
                    detected_at=datetime.now(timezone.utc),
                )
                db.add(incident)
                created.append(incident)
    if created:
        await db.flush()
    return created
