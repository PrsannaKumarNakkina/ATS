from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import (
    create_access_token, create_refresh_token, hash_password,
    hash_token, verify_password,
)
from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.auth import LoginHistory, PasswordResetToken, UserSession
from app.models.user import User

router = APIRouter()


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: str
    role: str
    full_name: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


async def _log_login(db: AsyncSession, user_id, email: str, success: bool, reason: str | None, request: Request):
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    db.add(LoginHistory(user_id=user_id, email_attempted=email, success=success, failure_reason=reason, ip_address=ip, user_agent=ua))
    await db.commit()


@router.post("/login", response_model=LoginResponse)
async def login(body: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email, User.deleted_at.is_(None)))
    user = result.scalar_one_or_none()

    if not user or not verify_password(body.password, user.password_hash):
        uid = user.user_id if user else None
        await _log_login(db, uid, body.email, False, "INVALID_CREDENTIALS", request)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    if not user.is_active:
        await _log_login(db, user.user_id, body.email, False, "ACCOUNT_INACTIVE", request)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive")

    access_token = create_access_token({"sub": str(user.user_id), "role": user.role.role_name})
    raw_refresh, hashed_refresh = create_refresh_token()

    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    session = UserSession(
        user_id=user.user_id,
        refresh_token_hash=hashed_refresh,
        ip_address=ip,
        user_agent=ua,
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days),
    )
    db.add(session)
    user.last_login_at = datetime.now(timezone.utc)
    await _log_login(db, user.user_id, body.email, True, None, request)

    return LoginResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        user_id=str(user.user_id),
        role=user.role.role_name,
        full_name=user.full_name,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    token_hash = hash_token(body.refresh_token)
    result = await db.execute(select(UserSession).where(UserSession.refresh_token_hash == token_hash))
    session = result.scalar_one_or_none()

    if not session or not session.is_valid:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token")

    result = await db.execute(select(User).where(User.user_id == session.user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive")

    access_token = create_access_token({"sub": str(user.user_id), "role": user.role.role_name})
    return TokenResponse(access_token=access_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    token_hash = hash_token(body.refresh_token)
    await db.execute(
        update(UserSession)
        .where(UserSession.refresh_token_hash == token_hash)
        .values(revoked_at=datetime.now(timezone.utc), revoked_reason="USER_LOGOUT")
    )
    await db.commit()


@router.get("/me")
async def me(current_user: User = Depends(get_current_user)):
    return {
        "user_id": str(current_user.user_id),
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role.role_name,
        "dept_id": str(current_user.dept_id) if current_user.dept_id else None,
    }
