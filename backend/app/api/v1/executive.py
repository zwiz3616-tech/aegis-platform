import uuid
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import RequestContext, require_permission
from app.schemas.executive import ExecutiveOverview
from app.services import executive_service

router = APIRouter(prefix="/executive", tags=["executive"])


@router.get("/overview", response_model=ExecutiveOverview)
async def overview(
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    department_id: uuid.UUID | None = Query(None),
    ctx: RequestContext = Depends(require_permission("executive.read")),
    db: AsyncSession = Depends(get_db),
):
    period_end = date_to or date.today()
    period_start = date_from or (period_end - timedelta(days=90))
    return await executive_service.get_overview(db, ctx.organization_id, period_start, period_end, department_id)
