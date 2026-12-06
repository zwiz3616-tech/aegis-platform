import uuid
from dataclasses import dataclass

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import decode_token
from app.models.rbac import Membership, Role, RolePermission, Permission
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class RequestContext:
    """Server-derived auth context. organization_id here is the ONLY source of
    tenant scoping used by repositories — never trust a client-supplied org id."""

    user: User
    organization_id: uuid.UUID
    membership: Membership
    permission_codes: set[str]
    is_super_admin: bool


async def get_current_context(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> RequestContext:
    if credentials is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    try:
        payload = decode_token(credentials.credentials)
    except jwt.PyJWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")

    if payload.get("type") != "access":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong token type")

    user_id = uuid.UUID(payload["sub"])
    org_id = uuid.UUID(payload["org_id"])

    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found or inactive")

    membership = (
        await db.execute(
            select(Membership).where(
                Membership.user_id == user_id,
                Membership.organization_id == org_id,
                Membership.status == "active",
            )
        )
    ).scalar_one_or_none()
    if membership is None and not user.is_super_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No active membership in this organization")

    permission_codes: set[str] = set()
    if membership is not None:
        rows = await db.execute(
            select(Permission.code)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .where(RolePermission.role_id == membership.role_id)
        )
        permission_codes = {r[0] for r in rows.all()}

    return RequestContext(
        user=user,
        organization_id=org_id,
        membership=membership,
        permission_codes=permission_codes,
        is_super_admin=user.is_super_admin,
    )


def require_permission(code: str):
    async def _dep(ctx: RequestContext = Depends(get_current_context)) -> RequestContext:
        if ctx.is_super_admin or code in ctx.permission_codes:
            return ctx
        raise HTTPException(status.HTTP_403_FORBIDDEN, f"Missing permission: {code}")

    return _dep
