"""Sequential workflow execution engine.

A workflow version's `definition` is `{"nodes": [...], "edges": [...]}`.
Each node has `id`, `type`, and `config`. Implemented node types:
`trigger` (no-op entry point), `condition`, `transform`, `approval`,
`notification`. Any other type is honestly reported as not executable — see
SYSTEM_ARCHITECTURE.md §7.
"""

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import RequestContext
from app.models.audit import AuditEvent
from app.models.workflow import ApprovalRequest, WorkflowExecution, WorkflowVersion

IMPLEMENTED_STEP_TYPES = {"trigger", "condition", "transform", "approval", "notification", "output"}


def _next_node(definition: dict, current_id: str | None) -> dict | None:
    nodes = {n["id"]: n for n in definition["nodes"]}
    if current_id is None:
        trigger_edges = [e for e in definition["edges"] if e["from"] == "__start__"]
        return nodes.get(trigger_edges[0]["to"]) if trigger_edges else nodes.get(definition["nodes"][0]["id"])
    outgoing = [e for e in definition["edges"] if e["from"] == current_id]
    return nodes.get(outgoing[0]["to"]) if outgoing else None


def _run_condition(node: dict, context: dict[str, Any]) -> bool:
    field = node["config"]["field"]
    operator = node["config"]["operator"]
    value = node["config"]["value"]
    actual = context.get(field)
    if operator == "eq":
        return actual == value
    if operator == "gt":
        return actual is not None and actual > value
    if operator == "lt":
        return actual is not None and actual < value
    raise ValueError(f"Unsupported condition operator: {operator}")


def _run_transform(node: dict, context: dict[str, Any]) -> dict[str, Any]:
    source_field = node["config"]["source_field"]
    target_field = node["config"]["target_field"]
    operation = node["config"].get("operation", "copy")
    value = context.get(source_field)
    if operation == "copy":
        context[target_field] = value
    elif operation == "multiply":
        context[target_field] = (value or 0) * node["config"].get("factor", 1)
    return context


async def execute_workflow(
    db: AsyncSession, ctx: RequestContext, workflow_id: uuid.UUID, version: WorkflowVersion, input_context: dict
) -> WorkflowExecution:
    execution = WorkflowExecution(
        workflow_id=workflow_id,
        workflow_version_id=version.id,
        triggered_by=ctx.user.id,
        status="running",
        started_at=datetime.now(timezone.utc),
        steps=[],
    )
    db.add(execution)
    await db.flush()

    context = dict(input_context)
    node = _next_node(version.definition, None)
    step_log: list[dict] = []

    while node is not None:
        node_type = node["type"]
        execution.current_step_id = node["id"]

        if node_type not in IMPLEMENTED_STEP_TYPES:
            step_log.append({"node_id": node["id"], "type": node_type, "status": "skipped_not_executable"})
            node = _next_node(version.definition, node["id"])
            continue

        if node_type == "trigger":
            step_log.append({"node_id": node["id"], "type": node_type, "status": "ok"})

        elif node_type == "condition":
            passed = _run_condition(node, context)
            step_log.append({"node_id": node["id"], "type": node_type, "status": "ok", "result": passed})
            if not passed:
                execution.status = "succeeded"
                execution.finished_at = datetime.now(timezone.utc)
                execution.steps = step_log
                await db.commit()
                return execution

        elif node_type == "transform":
            context = _run_transform(node, context)
            step_log.append({"node_id": node["id"], "type": node_type, "status": "ok", "context": context})

        elif node_type == "approval":
            approval = ApprovalRequest(
                organization_id=ctx.organization_id,
                type="workflow_step",
                target_type="workflow_execution",
                target_id=str(execution.id),
                requested_by=ctx.user.id,
                reason=node["config"].get("reason", "Workflow approval step"),
            )
            db.add(approval)
            await db.flush()
            step_log.append({"node_id": node["id"], "type": node_type, "status": "pending_approval", "approval_id": str(approval.id)})
            execution.status = "paused"
            execution.steps = step_log
            await db.commit()
            return execution

        elif node_type == "notification":
            db.add(
                AuditEvent(
                    organization_id=ctx.organization_id,
                    actor_user_id=ctx.user.id,
                    action="workflow.notification",
                    target_type="workflow_execution",
                    target_id=str(execution.id),
                    metadata_json={"message": node["config"].get("message", "")},
                )
            )
            step_log.append({"node_id": node["id"], "type": node_type, "status": "logged"})

        elif node_type == "output":
            step_log.append({"node_id": node["id"], "type": node_type, "status": "ok", "context": context})

        node = _next_node(version.definition, node["id"])

    execution.status = "succeeded"
    execution.finished_at = datetime.now(timezone.utc)
    execution.steps = step_log
    await db.commit()
    return execution


async def resume_after_approval(db: AsyncSession, ctx: RequestContext, execution: WorkflowExecution, version: WorkflowVersion, approved: bool) -> WorkflowExecution:
    if not approved:
        execution.status = "failed"
        execution.finished_at = datetime.now(timezone.utc)
        await db.commit()
        return execution

    node = _next_node(version.definition, execution.current_step_id)
    context: dict[str, Any] = {}
    step_log = list(execution.steps)

    while node is not None:
        node_type = node["type"]
        execution.current_step_id = node["id"]
        if node_type == "notification":
            db.add(
                AuditEvent(
                    organization_id=ctx.organization_id,
                    actor_user_id=ctx.user.id,
                    action="workflow.notification",
                    target_type="workflow_execution",
                    target_id=str(execution.id),
                    metadata_json={"message": node["config"].get("message", "")},
                )
            )
            step_log.append({"node_id": node["id"], "type": node_type, "status": "logged"})
        elif node_type == "output":
            step_log.append({"node_id": node["id"], "type": node_type, "status": "ok", "context": context})
        else:
            step_log.append({"node_id": node["id"], "type": node_type, "status": "skipped_after_resume"})
        node = _next_node(version.definition, node["id"])

    execution.status = "succeeded"
    execution.finished_at = datetime.now(timezone.utc)
    execution.steps = step_log
    await db.commit()
    return execution
