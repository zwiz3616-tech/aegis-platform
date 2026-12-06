import uuid

from pydantic import BaseModel, EmailStr


class DepartmentCreate(BaseModel):
    name: str
    parent_department_id: uuid.UUID | None = None


class DepartmentOut(DepartmentCreate):
    id: uuid.UUID

    class Config:
        from_attributes = True


class UserInvite(BaseModel):
    email: EmailStr
    full_name: str
    role_name: str  # org_admin|executive|manager|employee
    department_id: uuid.UUID | None = None
    temporary_password: str


class MembershipOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    role_id: uuid.UUID
    department_id: uuid.UUID | None
    status: str

    class Config:
        from_attributes = True


class OrganizationOut(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    plan: str
    is_demo: bool

    class Config:
        from_attributes = True
