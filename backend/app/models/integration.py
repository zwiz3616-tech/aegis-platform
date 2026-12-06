from sqlalchemy import JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.mixins import UUIDPKMixin, TimestampMixin, TenantScopedMixin


class Integration(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "integrations"

    name: Mapped[str]
    provider: Mapped[str]
    auth_type: Mapped[str] = mapped_column(default="none")
    config: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(default="not_connected")  # not_connected|connected|error
    last_synced_at: Mapped[str | None] = mapped_column(nullable=True)
