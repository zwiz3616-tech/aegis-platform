import uuid
from typing import Any, AsyncIterator

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.providers.anthropic_provider import AnthropicProvider
from app.ai.tools import registry as tool_registry
from app.core.deps import RequestContext
from app.core.pricing import estimate_cost_usd
from app.models.conversation import Conversation, Message
from app.models.governance import ModelUsage

SYSTEM_INSTRUCTIONS = """You are AEGIS Intelligence, an enterprise AI assistant.
Answer using the provided tools to retrieve real company data — never invent
financial figures, metrics, or document contents. When you use a tool,
clearly ground your answer in its result. When you cite a document, only
cite (document_id, chunk) pairs actually returned by search_company_documents.
Consequential actions (reports, approvals) go through the appropriate tool,
which may create a pending approval rather than act immediately — tell the
user when that happens."""

MAX_TOOL_ROUNDS = 6


async def get_or_create_conversation(
    db: AsyncSession, ctx: RequestContext, conversation_id: uuid.UUID | None
) -> Conversation:
    if conversation_id:
        convo = (
            await db.execute(
                select(Conversation).where(
                    Conversation.id == conversation_id, Conversation.organization_id == ctx.organization_id
                )
            )
        ).scalar_one_or_none()
        if convo is not None:
            return convo
    convo = Conversation(organization_id=ctx.organization_id, user_id=ctx.user.id)
    db.add(convo)
    await db.flush()
    return convo


async def _history_as_messages(db: AsyncSession, conversation_id: uuid.UUID) -> list[dict[str, Any]]:
    rows = (
        await db.execute(
            select(Message).where(Message.conversation_id == conversation_id).order_by(Message.created_at)
        )
    ).scalars().all()
    messages: list[dict[str, Any]] = []
    for row in rows:
        if row.role in ("user", "assistant"):
            messages.append({"role": row.role, "content": row.content})
    return messages


async def send_message(
    db: AsyncSession, ctx: RequestContext, conversation: Conversation, user_text: str
) -> AsyncIterator[str]:
    """Runs one user turn: persists the user message, runs the Claude
    tool-calling loop (bounded by MAX_TOOL_ROUNDS), streams the final answer,
    and persists the assistant message + citations."""
    db.add(Message(conversation_id=conversation.id, role="user", content=user_text))
    await db.flush()

    provider = AnthropicProvider()
    tools = tool_registry.all_tool_definitions()
    history = await _history_as_messages(db, conversation.id)

    citations: list[dict[str, Any]] = []
    tool_call_log: list[dict[str, Any]] = []

    for _ in range(MAX_TOOL_ROUNDS):
        result = await provider.complete(SYSTEM_INSTRUCTIONS, history, tools=tools)

        db.add(
            ModelUsage(
                organization_id=ctx.organization_id,
                provider=provider.name,
                model=provider.model,
                request_type="chat",
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                latency_ms=result.latency_ms,
                estimated_cost_usd=estimate_cost_usd(provider.model, result.input_tokens, result.output_tokens),
            )
        )

        if not result.tool_uses:
            yield result.text
            db.add(
                Message(
                    conversation_id=conversation.id,
                    role="assistant",
                    content=result.text,
                    tool_calls=tool_call_log or None,
                    citations=citations or None,
                )
            )
            await db.commit()
            return

        assistant_blocks = [{"type": "text", "text": result.text}] if result.text else []
        assistant_blocks += [
            {"type": "tool_use", "id": tu.id, "name": tu.name, "input": tu.input} for tu in result.tool_uses
        ]
        history.append({"role": "assistant", "content": assistant_blocks})

        tool_result_blocks = []
        for tool_use in result.tool_uses:
            try:
                tool_output = await tool_registry.execute_tool(db, ctx, tool_use.name, tool_use.input)
            except tool_registry.ToolPermissionError as exc:
                tool_output = {"error": str(exc)}
            except tool_registry.UnknownToolError as exc:
                tool_output = {"error": str(exc)}

            tool_call_log.append({"name": tool_use.name, "input": tool_use.input, "output": tool_output})
            if tool_use.name == "search_company_documents":
                for item in tool_output.get("results", []):
                    citations.append({"document_id": item["document_id"], "chunk_id": item["chunk_id"]})

            tool_result_blocks.append(
                {"type": "tool_result", "tool_use_id": tool_use.id, "content": str(tool_output)}
            )
        history.append({"role": "user", "content": tool_result_blocks})

    yield "I reached the maximum number of tool-use steps for this turn. Please refine your question."
    db.add(
        Message(
            conversation_id=conversation.id,
            role="assistant",
            content="Reached max tool-use steps.",
            tool_calls=tool_call_log or None,
        )
    )
    await db.commit()
