import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import RequestContext, require_permission
from app.models.integration import Integration
from app.repositories.base import TenantScopedRepository
from app.schemas.integration import IntegrationCreate, IntegrationOut

router = APIRouter(prefix="/integrations", tags=["integrations"])


class IntegrationRepo(TenantScopedRepository[Integration]):
    model = Integration


@router.get("", response_model=list[IntegrationOut])
async def list_integrations(ctx: RequestContext = Depends(require_permission("org.admin")), db: AsyncSession = Depends(get_db)):
    return await IntegrationRepo(db, ctx.organization_id).list(limit=200)


@router.post("", response_model=IntegrationOut, status_code=201)
async def create_integration(
    payload: IntegrationCreate,
    ctx: RequestContext = Depends(require_permission("org.admin")),
    db: AsyncSession = Depends(get_db),
):
    integration = Integration(**payload.model_dump(), status="not_connected")
    await IntegrationRepo(db, ctx.organization_id).add(integration)
    await db.commit()
    return integration


@router.post("/{integration_id}/test", response_model=IntegrationOut)
async def test_integration(
    integration_id: uuid.UUID,
    ctx: RequestContext = Depends(require_permission("org.admin")),
    db: AsyncSession = Depends(get_db),
):
    """Honest test-connection: only REST integrations with a configured base_url
    are actually probed (HEAD request); anything else reports not_connected
    rather than faking success. See SYSTEM_ARCHITECTURE.md / MODULE 15."""
    repo = IntegrationRepo(db, ctx.organization_id)
    integration = await repo.get(integration_id)
    if integration is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Integration not found")

    base_url = integration.config.get("base_url")
    if integration.provider == "rest" and base_url:
        import httpx

        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.head(base_url)
            integration.status = "connected" if resp.status_code < 500 else "error"
        except httpx.HTTPError:
            integration.status = "error"
    else:
        integration.status = "not_connected"

    await db.commit()
    return integration
