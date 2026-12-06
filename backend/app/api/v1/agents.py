import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.runtime import run_agent
from app.core.db import get_db
from app.core.deps import RequestContext, require_permission
from app.models.agent import Agent, AgentCollection, AgentExecution, AgentTool
from app.repositories.base import TenantScopedRepository
from app.schemas.agent import AgentCreate, AgentExecutionOut, AgentOut, AgentRunRequest

router = APIRouter(prefix="/agents", tags=["agents"])


class AgentRepo(TenantScopedRepository[Agent]):
    model = Agent


@router.get("", response_model=list[AgentOut])
async def list_agents(ctx: RequestContext = Depends(require_permission("agents.read")), db: AsyncSession = Depends(get_db)):
    return await AgentRepo(db, ctx.organization_id).list(limit=200)


@router.post("", response_model=AgentOut, status_code=201)
async def create_agent(
    payload: AgentCreate,
    ctx: RequestContext = Depends(require_permission("agents.write")),
    db: AsyncSession = Depends(get_db),
):
    agent = Agent(
        name=payload.name,
        purpose=payload.purpose,
        system_instructions=payload.system_instructions,
        provider=payload.provider,
        model=payload.model,
        max_steps=payload.max_steps,
        max_duration_seconds=payload.max_duration_seconds,
        created_by=ctx.user.id,
        status="draft",
    )
    await AgentRepo(db, ctx.organization_id).add(agent)
    for code in payload.tool_codes:
        db.add(AgentTool(agent_id=agent.id, tool_code=code))
    for collection_id in payload.collection_ids:
        db.add(AgentCollection(agent_id=agent.id, collection_id=collection_id))
    await db.commit()
    return agent


@router.post("/{agent_id}/publish", response_model=AgentOut)
async def publish_agent(
    agent_id: uuid.UUID,
    ctx: RequestContext = Depends(require_permission("agents.publish")),
    db: AsyncSession = Depends(get_db),
):
    repo = AgentRepo(db, ctx.organization_id)
    agent = await repo.get(agent_id)
    if agent is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Agent not found")
    agent.status = "published"
    await db.commit()
    return agent


@router.post("/{agent_id}/disable", response_model=AgentOut)
async def disable_agent(
    agent_id: uuid.UUID,
    ctx: RequestContext = Depends(require_permission("agents.publish")),
    db: AsyncSession = Depends(get_db),
):
    repo = AgentRepo(db, ctx.organization_id)
    agent = await repo.get(agent_id)
    if agent is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Agent not found")
    agent.status = "disabled"
    await db.commit()
    return agent


@router.post("/{agent_id}/run", response_model=AgentExecutionOut)
async def run(
    agent_id: uuid.UUID,
    payload: AgentRunRequest,
    ctx: RequestContext = Depends(require_permission("agents.read")),
    db: AsyncSession = Depends(get_db),
):
    repo = AgentRepo(db, ctx.organization_id)
    agent = await repo.get(agent_id)
    if agent is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Agent not found")
    if agent.status != "published":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Agent must be published before it can be run")
    return await run_agent(db, ctx, agent, payload.input)


@router.post("/{agent_id}/test", response_model=AgentExecutionOut)
async def test(
    agent_id: uuid.UUID,
    payload: AgentRunRequest,
    ctx: RequestContext = Depends(require_permission("agents.write")),
    db: AsyncSession = Depends(get_db),
):
    repo = AgentRepo(db, ctx.organization_id)
    agent = await repo.get(agent_id)
    if agent is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Agent not found")
    return await run_agent(db, ctx, agent, payload.input)


@router.get("/{agent_id}/executions", response_model=list[AgentExecutionOut])
async def list_executions(
    agent_id: uuid.UUID,
    ctx: RequestContext = Depends(require_permission("agents.read")),
    db: AsyncSession = Depends(get_db),
):
    agent = await AgentRepo(db, ctx.organization_id).get(agent_id)
    if agent is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Agent not found")
    rows = (
        await db.execute(select(AgentExecution).where(AgentExecution.agent_id == agent_id))
    ).scalars().all()
    return rows
