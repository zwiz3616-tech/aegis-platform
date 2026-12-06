import uuid

from sqlalchemy import ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.mixins import UUIDPKMixin, TimestampMixin, TenantScopedMixin


class ReportTemplate(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "report_templates"

    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=True
    )
    name: Mapped[str]
    module: Mapped[str]  # executive|finance|operations|risk
    query_spec: Mapped[dict] = mapped_column(JSON, default=dict)


class Report(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "reports"

    template_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("report_templates.id"))
    generated_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    parameters: Mapped[dict] = mapped_column(JSON, default=dict)
    source_refs: Mapped[list] = mapped_column(JSON, default=list)
    file_path: Mapped[str | None] = mapped_column(nullable=True)
