import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rbac_catalog import PERMISSIONS, SYSTEM_ROLES
from app.models.rbac import Permission, Role, RolePermission


async def ensure_global_permissions(db: AsyncSession) -> dict[str, Permission]:
    """Idempotently ensures the global permission catalog exists. Permissions
    are global (not per-org); roles are per-org so each org can customize."""
    existing = {p.code: p for p in (await db.execute(select(Permission))).scalars().all()}
    for code, description in PERMISSIONS:
        if code not in existing:
            perm = Permission(code=code, description=description)
            db.add(perm)
            existing[code] = perm
    await db.flush()
    return existing


async def bootstrap_org_roles(db: AsyncSession, organization_id: uuid.UUID) -> dict[str, Role]:
    """Creates the system roles (org_admin, executive, manager, employee) for a
    freshly created organization, wired to the global permission catalog."""
    permissions = await ensure_global_permissions(db)
    roles: dict[str, Role] = {}
    for role_name, perm_codes in SYSTEM_ROLES.items():
        role = Role(organization_id=organization_id, name=role_name, is_system=True)
        db.add(role)
        await db.flush()
        for code in perm_codes:
            db.add(RolePermission(role_id=role.id, permission_id=permissions[code].id))
        roles[role_name] = role
    await db.flush()
    return roles
