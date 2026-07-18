from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import get_settings
from app.core.security import ALGORITHM
from app.db.session import get_session
from app.models.entities import User

bearer = HTTPBearer(auto_error=False)


async def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), session: AsyncSession = Depends(get_session)) -> User | None:
    if not credentials:
        return None
    try:
        subject = jwt.decode(credentials.credentials, get_settings().jwt_secret, algorithms=[ALGORITHM]).get("sub")
    except JWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid access token") from exc
    if not subject:
        raise HTTPException(status_code=401, detail="Invalid access token")
    user = (await session.execute(select(User).where(User.id == subject))).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="User no longer exists")
    return user
