"""Seeds one clearly-labeled synthetic demo organization: departments, users,
financial records, budgets, operational KPIs/exception rules, risks, policy
documents, a workflow, and two example agents — all `is_demo=True`/
`is_demo_data=True` so the UI can badge them honestly. See
PRODUCT_REQUIREMENTS.md §20 for the demo scenario this supports.

Run with: python -m app.seed.seed
"""

import asyncio
import random
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select

from app.core.db import AsyncSessionLocal
from app.core.security import hash_password
from app.models.agent import Agent, AgentTool
from app.models.department import Department
from app.models.finance import Budget, FinancialRecord
from app.models.operations import ExceptionRule, OperationalKPI, Task
from app.models.organization import Organization
from app.models.rbac import Membership
from app.models.report import ReportTemplate
from app.models.risk import CompliancePolicy, Risk
from app.models.user import User
from app.models.workflow import Workflow, WorkflowVersion
from app.services.rbac_bootstrap import bootstrap_org_roles

DEMO_USERS = [
    ("exec@aegis-demo.com", "Morgan Reyes", "executive"),
    ("manager.sales@aegis-demo.com", "Priya Nair", "manager"),
    ("manager.ops@aegis-demo.com", "Lee Osei", "manager"),
    ("employee@aegis-demo.com", "Sam Rivera", "employee"),
]
DEMO_PASSWORD = "DemoPass123!"


async def seed_global_report_templates(db):
    templates = [
        ("Executive Summary", "executive", {}),
        ("Financial Performance", "finance", {}),
        ("Budget Variance", "operations", {}),
    ]
    for name, module, spec in templates:
        db.add(ReportTemplate(organization_id=None, name=name, module=module, query_spec=spec))
    await db.flush()


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        existing = await db.scalar(select(Organization).where(Organization.slug == "aegis-demo"))
        if existing is not None:
            print("Demo organization 'aegis-demo' already exists, skipping seed.")
            return

        org = Organization(name="AEGIS Demo Enterprises", slug="aegis-demo", is_demo=True)
        db.add(org)
        await db.flush()

        roles = await bootstrap_org_roles(db, org.id)
        await seed_global_report_templates(db)

        admin = User(
            email="admin@aegis-demo.com", full_name="Dana Whitfield", hashed_password=hash_password(DEMO_PASSWORD)
        )
        db.add(admin)
        await db.flush()
        db.add(Membership(user_id=admin.id, organization_id=org.id, role_id=roles["org_admin"].id))

        sales = Department(organization_id=org.id, name="Sales")
        ops = Department(organization_id=org.id, name="Operations")
        finance_dept = Department(organization_id=org.id, name="Finance")
        db.add_all([sales, ops, finance_dept])
        await db.flush()
        dept_by_name = {"Sales": sales, "Operations": ops, "Finance": finance_dept}

        for email, name, role_name in DEMO_USERS:
            dept = sales if "sales" in email else ops if "ops" in email else finance_dept
            user = User(email=email, full_name=name, hashed_password=hash_password(DEMO_PASSWORD))
            db.add(user)
            await db.flush()
            db.add(
                Membership(
                    user_id=user.id, organization_id=org.id, role_id=roles[role_name].id, department_id=dept.id
                )
            )

        today = date.today()
        random.seed(42)
        for month_offset in range(6, 0, -1):
            record_date = today - timedelta(days=30 * month_offset)
            revenue = 180_000 + random.randint(-15_000, 25_000)
            expense = 140_000 + random.randint(-10_000, 20_000)
            db.add(
                FinancialRecord(
                    organization_id=org.id,
                    department_id=sales.id,
                    category="revenue",
                    amount=revenue,
                    record_date=record_date,
                    source="demo_seed",
                    is_demo_data=True,
                )
            )
            db.add(
                FinancialRecord(
                    organization_id=org.id,
                    department_id=ops.id,
                    category="expense",
                    amount=expense,
                    record_date=record_date,
                    source="demo_seed",
                    is_demo_data=True,
                )
            )

        db.add(
            Budget(
                organization_id=org.id,
                department_id=ops.id,
                period_start=today - timedelta(days=180),
                period_end=today,
                category="expense",
                planned_amount=150_000,
            )
        )
        db.add(
            Budget(
                organization_id=org.id,
                department_id=sales.id,
                period_start=today - timedelta(days=180),
                period_end=today,
                category="revenue",
                planned_amount=190_000,
            )
        )

        db.add(
            OperationalKPI(
                organization_id=org.id,
                department_id=ops.id,
                name="sla_compliance_pct",
                target_value=95,
                actual_value=88,
                unit="%",
                period="current_quarter",
            )
        )
        db.add(
            ExceptionRule(
                organization_id=org.id,
                name="SLA below target",
                metric="sla_compliance_pct",
                operator="lt",
                threshold=90,
            )
        )
        db.add(
            Task(
                organization_id=org.id,
                department_id=ops.id,
                title="Review Q4 vendor contracts",
                status="open",
                due_date=datetime.now(timezone.utc) + timedelta(days=14),
                sla_hours=72,
            )
        )

        risk = Risk(
            organization_id=org.id,
            title="Key vendor concentration risk",
            category="operational",
            likelihood=3,
            impact=4,
            score=12,
            status="open",
            mitigation="Diversify supplier base across two additional vendors by Q2.",
        )
        db.add(risk)
        db.add(CompliancePolicy(organization_id=org.id, title="Data Retention Policy v2"))

        workflow = Workflow(organization_id=org.id, name="New Vendor Approval", created_by=admin.id, status="active")
        db.add(workflow)
        await db.flush()
        definition = {
            "nodes": [
                {"id": "start", "type": "trigger", "config": {}},
                {
                    "id": "check_amount",
                    "type": "condition",
                    "config": {"field": "contract_value", "operator": "gt", "value": 10000},
                },
                {"id": "approve", "type": "approval", "config": {"reason": "New vendor contract over $10,000"}},
                {"id": "notify", "type": "notification", "config": {"message": "Vendor contract approved"}},
                {"id": "end", "type": "output", "config": {}},
            ],
            "edges": [
                {"from": "__start__", "to": "start"},
                {"from": "start", "to": "check_amount"},
                {"from": "check_amount", "to": "approve"},
                {"from": "approve", "to": "notify"},
                {"from": "notify", "to": "end"},
            ],
        }
        db.add(WorkflowVersion(workflow_id=workflow.id, version=1, definition=definition, is_current=True))

        exec_agent = Agent(
            organization_id=org.id,
            name="Executive Research Analyst",
            purpose="Summarizes company performance and surfaces risks for leadership.",
            system_instructions="You are an executive research analyst. Use get_company_overview and get_operational_exceptions to ground every answer in real data.",
            max_steps=6,
            max_duration_seconds=45,
            status="published",
            created_by=admin.id,
        )
        finance_agent = Agent(
            organization_id=org.id,
            name="Financial Analysis Agent",
            purpose="Answers budget and variance questions from real financial records.",
            system_instructions="You are a financial analyst. Use get_financial_summary and get_budget_variance. Never invent numbers.",
            max_steps=6,
            max_duration_seconds=45,
            status="published",
            created_by=admin.id,
        )
        db.add_all([exec_agent, finance_agent])
        await db.flush()
        for code in ("get_company_overview", "get_operational_exceptions"):
            db.add(AgentTool(agent_id=exec_agent.id, tool_code=code))
        for code in ("get_financial_summary", "get_budget_variance"):
            db.add(AgentTool(agent_id=finance_agent.id, tool_code=code))

        await db.commit()
        print(f"Seeded demo organization '{org.slug}' (id={org.id}).")
        print(f"Admin login: admin@aegis-demo.com / {DEMO_PASSWORD}")
        for email, _, role_name in DEMO_USERS:
            print(f"  {role_name} login: {email} / {DEMO_PASSWORD}")


if __name__ == "__main__":
    asyncio.run(seed())
