import uuid

from sqlalchemy import ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.mixins import UUIDPKMixin, TimestampMixin, TenantScopedMixin


class Agent(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "agents"

    name: Mapped[str]
    purpose: Mapped[str] = mapped_column(default="")
    system_instructions: Mapped[str] = mapped_column(default="")
    provider: Mapped[str] = mapped_column(default="anthropic")
    model: Mapped[str] = mapped_column(default="claude-sonnet-5-5")
    max_steps: Mapped[int] = mapped_column(default=8)
    max_duration_seconds: Mapped[int] = mapped_column(default=60)
    status: Mapped[str] = mapped_column(default="draft")  # draft|published|disabled
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))


class AgentTool(Base):
    __tablename__ = "agent_tools"

    agent_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("agents.id"), primary_key=True)
    tool_code: Mapped[str] = mapped_column(primary_key=True)


class AgentCollection(Base):
    __tablename__ = "agent_collections"

    agent_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("agents.id"), primary_key=True)
    collection_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("collections.id"), primary_key=True
    )


class AgentExecution(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "agent_executions"

    agent_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("agents.id"), index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    input: Mapped[str]
    steps: Mapped[list] = mapped_column(JSON, default=list)
    tool_calls: Mapped[list] = mapped_column(JSON, default=list)
    duration_ms: Mapped[int] = mapped_column(default=0)
    result: Mapped[str | None] = mapped_column(nullable=True)
    error: Mapped[str | None] = mapped_column(nullable=True)
    approval_status: Mapped[str] = mapped_column(default="n/a")  # n/a|pending|approved|rejected
