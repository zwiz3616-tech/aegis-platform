import uuid

from pydantic import BaseModel, EmailStr, Field


class RegisterOrganizationRequest(BaseModel):
    organization_name: str = Field(min_length=2, max_length=200)
    admin_full_name: str = Field(min_length=2, max_length=200)
    admin_email: EmailStr
    admin_password: str = Field(min_length=8, max_length=200)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class UserOut(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    is_super_admin: bool

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    user: UserOut
    organization_id: uuid.UUID
