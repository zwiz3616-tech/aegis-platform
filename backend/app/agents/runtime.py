"""Bounded agent execution runtime.

NOTE (see DEVELOPMENT_STATUS.md): the master spec calls for LangGraph-based
orchestration. This build implements the same bounded, auditable
tool-calling loop directly against the AIProvider/tool-registry
abstractions, since the agents here are single-actor multi-step tool users
rather than multi-agent graphs. The loop enforces `max_steps` and
`max_duration_seconds` exactly as LangGraph would via a graph recursion
limit — swapping in a LangGraph `StateGraph` later is a drop-in replacement
behind this same function signature, not a redesign.
"""

import time
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.providers.anthropic_provider import AnthropicProvider
from app.ai.tools import registry as tool_registry
from app.core.deps import RequestContext
from app.core.pricing import estimate_cost_usd
from app.models.agent import Agent, AgentExecution, AgentTool
from app.models.governance import ModelUsage


class StepLimitExceeded(Exception):
    pass


class TimeLimitExceeded(Exception):
    pass


async def run_agent(db: AsyncSession, ctx: RequestContext, agent: Agent, user_input: str) -> AgentExecution:
    execution = AgentExecution(agent_id=agent.id, user_id=ctx.user.id, input=user_input, approval_status="n/a")
    db.add(execution)
    await db.flush()

    provider = AnthropicProvider(model=agent.model)
    tool_codes = [
        row[0] for row in (await db.execute(select(AgentTool.tool_code).where(AgentTool.agent_id == agent.id))).all()
    ]
    tools = tool_registry.tool_definitions_for(tool_codes) if tool_codes else tool_registry.all_tool_definitions()

    messages = [{"role": "user", "content": user_input}]
    steps: list[dict] = []
    tool_calls: list[dict] = []
    start = time.monotonic()

    try:
        for step_index in range(agent.max_steps):
            if time.monotonic() - start > agent.max_duration_seconds:
                raise TimeLimitExceeded(f"Exceeded max_duration_seconds={agent.max_duration_seconds}")

            result = await provider.complete(agent.system_instructions or "", messages, tools=tools)
            db.add(
                ModelUsage(
                    organization_id=ctx.organization_id,
                    provider=provider.name,
                    model=provider.model,
                    request_type="agent",
                    input_tokens=result.input_tokens,
                    output_tokens=result.output_tokens,
                    latency_ms=result.latency_ms,
                    estimated_cost_usd=estimate_cost_usd(provider.model, result.input_tokens, result.output_tokens),
                )
            )
            steps.append({"step": step_index, "text": result.text, "stop_reason": result.stop_reason})

            if not result.tool_uses:
                execution.result = result.text
                execution.steps = steps
                execution.tool_calls = tool_calls
                execution.duration_ms = int((time.monotonic() - start) * 1000)
                await db.commit()
                return execution

            assistant_blocks = [{"type": "text", "text": result.text}] if result.text else []
            assistant_blocks += [
                {"type": "tool_use", "id": tu.id, "name": tu.name, "input": tu.input} for tu in result.tool_uses
            ]
            messages.append({"role": "assistant", "content": assistant_blocks})

            tool_result_blocks = []
            for tool_use in result.tool_uses:
                try:
                    output = await tool_registry.execute_tool(db, ctx, tool_use.name, tool_use.input)
                except (tool_registry.ToolPermissionError, tool_registry.UnknownToolError) as exc:
                    output = {"error": str(exc)}
                tool_calls.append({"name": tool_use.name, "input": tool_use.input, "output": output})
                if tool_use.name == "create_approval_request":
                    execution.approval_status = "pending"
                tool_result_blocks.append(
                    {"type": "tool_result", "tool_use_id": tool_use.id, "content": str(output)}
                )
            messages.append({"role": "user", "content": tool_result_blocks})

        raise StepLimitExceeded(f"Exceeded max_steps={agent.max_steps}")

    except (StepLimitExceeded, TimeLimitExceeded) as exc:
        execution.error = str(exc)
        execution.steps = steps
        execution.tool_calls = tool_calls
        execution.duration_ms = int((time.monotonic() - start) * 1000)
        await db.commit()
        return execution
