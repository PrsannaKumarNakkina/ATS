import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import hash_password
from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.lookup import Department, Role
from app.models.user import User

router = APIRouter()


class UserCreate(BaseModel):
    first_name: str = Field(..., max_length=100)
    last_name: str = Field(..., max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8)
    role_id: int
    dept_id: uuid.UUID | None = None


class UserUpdate(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    role_id: int | None = None
    dept_id: uuid.UUID | None = None
    is_active: bool | None = None


class UserOut(BaseModel):
    user_id: uuid.UUID
    first_name: str
    last_name: str
    email: str
    role_id: int
    role_name: str | None = None
    dept_id: uuid.UUID | None
    dept_name: str | None = None
    is_active: bool
    last_login_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


async def _user_out(u: User, db: AsyncSession) -> UserOut:
    role = await db.get(Role, u.role_id)
    dept = await db.get(Department, u.dept_id) if u.dept_id else None
    out = UserOut.model_validate(u)
    out.role_name = role.role_name if role else None
    out.dept_name = dept.dept_name if dept else None
    return out


@router.get("", response_model=list[UserOut])
async def list_users(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("ADMIN")),
):
    rows = await db.execute(select(User).where(User.deleted_at.is_(None)).order_by(User.created_at.desc()))
    users = rows.scalars().all()
    return [await _user_out(u, db) for u in users]


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def create_user(
    body: UserCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("ADMIN")),
):
    # check duplicate email
    existing = await db.execute(select(User).where(User.email == body.email, User.deleted_at.is_(None)))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        first_name=body.first_name,
        last_name=body.last_name,
        email=body.email,
        password_hash=hash_password(body.password),
        role_id=body.role_id,
        dept_id=body.dept_id,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return await _user_out(user, db)


@router.get("/me", response_model=UserOut)
async def get_me(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await _user_out(current_user, db)


@router.get("/{user_id}", response_model=UserOut)
async def get_user(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("ADMIN")),
):
    u = await db.get(User, user_id)
    if not u or u.deleted_at:
        raise HTTPException(status_code=404, detail="User not found")
    return await _user_out(u, db)


@router.patch("/{user_id}", response_model=UserOut)
async def update_user(
    user_id: uuid.UUID,
    body: UserUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("ADMIN")),
):
    u = await db.get(User, user_id)
    if not u or u.deleted_at:
        raise HTTPException(status_code=404, detail="User not found")
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(u, field, value)
    await db.commit()
    await db.refresh(u)
    return await _user_out(u, db)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def deactivate_user(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("ADMIN")),
):
    u = await db.get(User, user_id)
    if not u or u.deleted_at:
        raise HTTPException(status_code=404, detail="User not found")
    from datetime import datetime, timezone
    u.deleted_at = datetime.now(timezone.utc)
    u.is_active = False
    await db.commit()


@router.get("/lookup/roles")
async def list_roles(db: AsyncSession = Depends(get_db), _: User = Depends(require_roles("ADMIN"))):
    rows = await db.execute(select(Role))
    return [{"role_id": r.role_id, "role_name": r.role_name} for r in rows.scalars().all()]
