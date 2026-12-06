from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import RequestContext, get_current_context
from app.schemas.auth import LoginRequest, RefreshRequest, RegisterOrganizationRequest, TokenResponse, UserOut
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register-organization", response_model=TokenResponse, status_code=201)
async def register_organization(payload: RegisterOrganizationRequest, db: AsyncSession = Depends(get_db)):
    user, org = await auth_service.register_organization(db, payload)
    access_token, refresh_token = await auth_service.issue_tokens(db, user, org.id)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=UserOut.model_validate(user),
        organization_id=org.id,
    )


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    user, org_id = await auth_service.authenticate(db, payload.email, payload.password)
    access_token, refresh_token = await auth_service.issue_tokens(db, user, org_id)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=UserOut.model_validate(user),
        organization_id=org_id,
    )


@router.post("/refresh")
async def refresh(payload: RefreshRequest, db: AsyncSession = Depends(get_db)):
    access_token, org_id = await auth_service.refresh_access_token(db, payload.refresh_token)
    return {"access_token": access_token, "organization_id": str(org_id)}


@router.post("/logout", status_code=204)
async def logout(payload: RefreshRequest, db: AsyncSession = Depends(get_db)):
    await auth_service.revoke_session_for_refresh_token(db, payload.refresh_token)
    return None


@router.get("/me", response_model=UserOut)
async def me(ctx: RequestContext = Depends(get_current_context)):
    return UserOut.model_validate(ctx.user)
