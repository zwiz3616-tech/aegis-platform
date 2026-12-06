import uuid

from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.mixins import UUIDPKMixin, TimestampMixin, TenantScopedMixin


class Department(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "departments"

    name: Mapped[str]
    parent_department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id"), nullable=True
    )


class BusinessUnit(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "business_units"

    name: Mapped[str]
