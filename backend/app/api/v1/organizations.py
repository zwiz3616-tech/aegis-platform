from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import RequestContext, require_permission
from app.core.security import hash_password
from app.models.department import Department
from app.models.organization import Organization
from app.models.rbac import Membership, Role
from app.models.user import User
from app.repositories.base import TenantScopedRepository
from app.schemas.org import DepartmentCreate, DepartmentOut, MembershipOut, OrganizationOut, UserInvite

router = APIRouter(tags=["organizations"])


class DepartmentRepo(TenantScopedRepository[Department]):
    model = Department


@router.get("/organizations/current", response_model=OrganizationOut)
async def current_org(ctx: RequestContext = Depends(require_permission("executive.read")), db: AsyncSession = Depends(get_db)):
    org = (await db.execute(select(Organization).where(Organization.id == ctx.organization_id))).scalar_one()
    return org


@router.get("/departments", response_model=list[DepartmentOut])
async def list_departments(ctx: RequestContext = Depends(require_permission("executive.read")), db: AsyncSession = Depends(get_db)):
    return await DepartmentRepo(db, ctx.organization_id).list(limit=500)


@router.post("/departments", response_model=DepartmentOut, status_code=201)
async def create_department(
    payload: DepartmentCreate,
    ctx: RequestContext = Depends(require_permission("org.admin")),
    db: AsyncSession = Depends(get_db),
):
    dept = Department(**payload.model_dump())
    await DepartmentRepo(db, ctx.organization_id).add(dept)
    await db.commit()
    return dept


@router.get("/users", response_model=list[MembershipOut])
async def list_users(ctx: RequestContext = Depends(require_permission("users.read")), db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(select(Membership).where(Membership.organization_id == ctx.organization_id))
    ).scalars().all()
    return rows


@router.post("/users", response_model=MembershipOut, status_code=201)
async def invite_user(
    payload: UserInvite,
    ctx: RequestContext = Depends(require_permission("users.write")),
    db: AsyncSession = Depends(get_db),
):
    existing = (await db.execute(select(User).where(User.email == payload.email))).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "A user with this email already exists")

    role = (
        await db.execute(
            select(Role).where(Role.organization_id == ctx.organization_id, Role.name == payload.role_name)
        )
    ).scalar_one_or_none()
    if role is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Unknown role '{payload.role_name}' for this organization")

    user = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.temporary_password),
    )
    db.add(user)
    await db.flush()

    membership = Membership(
        user_id=user.id,
        organization_id=ctx.organization_id,
        role_id=role.id,
        department_id=payload.department_id,
    )
    db.add(membership)
    await db.commit()
    return membership
