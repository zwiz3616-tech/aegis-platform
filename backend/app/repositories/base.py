import uuid
from typing import Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import Base

ModelT = TypeVar("ModelT", bound=Base)


class TenantScopedRepository(Generic[ModelT]):
    """Base repository that injects organization_id on every query.

    Direct unscoped queries against tenant-owned tables should not be written
    outside this class; see SECURITY_DESIGN.md §3.
    """

    model: type[ModelT]

    def __init__(self, db: AsyncSession, organization_id: uuid.UUID):
        self.db = db
        self.organization_id = organization_id

    def _scoped(self):
        return select(self.model).where(self.model.organization_id == self.organization_id)

    async def get(self, id: uuid.UUID) -> ModelT | None:
        stmt = self._scoped().where(self.model.id == id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def list(self, limit: int = 100, offset: int = 0) -> list[ModelT]:
        stmt = self._scoped().limit(limit).offset(offset)
        return list((await self.db.execute(stmt)).scalars().all())

    async def add(self, obj: ModelT) -> ModelT:
        obj.organization_id = self.organization_id
        self.db.add(obj)
        await self.db.flush()
        return obj

    async def delete(self, obj: ModelT) -> None:
        await self.db.delete(obj)
        await self.db.flush()
