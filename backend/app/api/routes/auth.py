import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_session
from app.models.entities import User
from app.schemas.risk import AuthRegister, TokenResponse

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: AuthRegister, session: AsyncSession = Depends(get_session)):
    if (await session.execute(select(User).where(User.email == payload.email.lower()))).scalar_one_or_none():
        raise HTTPException(409, "An account with that email already exists")
    user = User(id=str(uuid.uuid4()), email=payload.email.lower(), password_hash=hash_password(payload.password))
    session.add(user)
    await session.commit()
    return TokenResponse(access_token=create_access_token(user.id))


@router.post("/token", response_model=TokenResponse)
async def login(payload: AuthRegister, session: AsyncSession = Depends(get_session)):
    user = (await session.execute(select(User).where(User.email == payload.email.lower()))).scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return TokenResponse(access_token=create_access_token(user.id))
