import re
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.audit import AuditEvent
from app.models.organization import Organization
from app.models.rbac import Membership
from app.models.user import Session as UserSession
from app.models.user import User
from app.schemas.auth import RegisterOrganizationRequest
from app.services.rbac_bootstrap import bootstrap_org_roles


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "org"


async def register_organization(db: AsyncSession, payload: RegisterOrganizationRequest) -> tuple[User, Organization]:
    existing_user = (
        await db.execute(select(User).where(User.email == payload.admin_email))
    ).scalar_one_or_none()
    if existing_user is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")

    base_slug = _slugify(payload.organization_name)
    slug = base_slug
    suffix = 1
    while (await db.execute(select(Organization).where(Organization.slug == slug))).scalar_one_or_none():
        suffix += 1
        slug = f"{base_slug}-{suffix}"

    org = Organization(name=payload.organization_name, slug=slug)
    db.add(org)
    await db.flush()

    roles = await bootstrap_org_roles(db, org.id)

    user = User(
        email=payload.admin_email,
        hashed_password=hash_password(payload.admin_password),
        full_name=payload.admin_full_name,
    )
    db.add(user)
    await db.flush()

    membership = Membership(user_id=user.id, organization_id=org.id, role_id=roles["org_admin"].id)
    db.add(membership)

    db.add(
        AuditEvent(
            organization_id=org.id,
            actor_user_id=user.id,
            action="organization.registered",
            target_type="organization",
            target_id=str(org.id),
        )
    )
    await db.commit()
    return user, org


async def authenticate(db: AsyncSession, email: str, password: str) -> tuple[User, uuid.UUID]:
    user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if user is None or not verify_password(password, user.hashed_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    if not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Account is deactivated")

    membership = (
        await db.execute(select(Membership).where(Membership.user_id == user.id, Membership.status == "active"))
    ).scalar_one_or_none()
    if membership is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No active organization membership")

    return user, membership.organization_id


async def issue_tokens(db: AsyncSession, user: User, organization_id: uuid.UUID) -> tuple[str, str]:
    access_token = create_access_token(str(user.id), str(organization_id))

    expires_at = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)
    session = UserSession(user_id=user.id, token_hash="", expires_at=expires_at)
    db.add(session)
    await db.flush()

    refresh_token = create_refresh_token(str(user.id), str(session.id))
    await db.commit()
    return access_token, refresh_token


async def refresh_access_token(db: AsyncSession, refresh_token: str) -> tuple[str, uuid.UUID]:
    try:
        payload = decode_token(refresh_token)
    except Exception:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token")
    if payload.get("type") != "refresh":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong token type")

    user_id = uuid.UUID(payload["sub"])
    session_id = uuid.UUID(payload["sid"])

    session = (await db.execute(select(UserSession).where(UserSession.id == session_id))).scalar_one_or_none()
    if (
        session is None
        or session.user_id != user_id
        or session.revoked_at is not None
        or session.expires_at < datetime.now(timezone.utc)
    ):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session revoked or expired")

    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found or inactive")

    membership = (
        await db.execute(select(Membership).where(Membership.user_id == user.id, Membership.status == "active"))
    ).scalar_one_or_none()
    if membership is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No active organization membership")

    return create_access_token(str(user.id), str(membership.organization_id)), membership.organization_id


async def revoke_session_for_refresh_token(db: AsyncSession, refresh_token: str) -> None:
    try:
        payload = decode_token(refresh_token)
    except Exception:
        return
    session_id = payload.get("sid")
    if not session_id:
        return
    session = (await db.execute(select(UserSession).where(UserSession.id == uuid.UUID(session_id)))).scalar_one_or_none()
    if session is not None:
        session.revoked_at = datetime.now(timezone.utc)
        await db.commit()
