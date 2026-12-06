import uuid

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import RequestContext, require_permission
from app.models.conversation import Conversation, Message
from app.schemas.conversation import ConversationOut, MessageOut, SendMessageRequest
from app.services.conversation_service import get_or_create_conversation, send_message

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationOut])
async def list_conversations(
    ctx: RequestContext = Depends(require_permission("conversations.use")), db: AsyncSession = Depends(get_db)
):
    rows = (
        await db.execute(
            select(Conversation)
            .where(Conversation.organization_id == ctx.organization_id, Conversation.user_id == ctx.user.id)
            .order_by(Conversation.created_at.desc())
        )
    ).scalars().all()
    return rows


@router.post("", response_model=ConversationOut, status_code=201)
async def create_conversation(
    ctx: RequestContext = Depends(require_permission("conversations.use")), db: AsyncSession = Depends(get_db)
):
    convo = await get_or_create_conversation(db, ctx, None)
    await db.commit()
    return convo


@router.get("/{conversation_id}/messages", response_model=list[MessageOut])
async def list_messages(
    conversation_id: uuid.UUID,
    ctx: RequestContext = Depends(require_permission("conversations.use")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(Message).where(Message.conversation_id == conversation_id).order_by(Message.created_at)
        )
    ).scalars().all()
    return rows


@router.post("/{conversation_id}/messages")
async def post_message(
    conversation_id: uuid.UUID,
    payload: SendMessageRequest,
    ctx: RequestContext = Depends(require_permission("conversations.use")),
    db: AsyncSession = Depends(get_db),
):
    conversation = await get_or_create_conversation(db, ctx, conversation_id)

    async def event_stream():
        async for chunk in send_message(db, ctx, conversation, payload.content):
            yield f"data: {chunk}\n\n"
        yield "event: done\ndata: {}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
