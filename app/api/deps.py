from typing import Generator, Annotated
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from jose import jwt, JWTError
from app.core.database import get_db
from app.core.config import settings

security = HTTPBearer()

async def get_current_user(token: Annotated[HTTPAuthorizationCredentials, Depends(security)]) -> str:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # Strip quotes if user manually pasted token with them (common Swagger UI mistake)
        token_str = token.credentials.strip("'").strip('"')
        # Also handle if user accidentally pasted "Bearer " into the Swagger HTTPBearer box
        if token_str.lower().startswith("bearer "):
            token_str = token_str[7:].strip()
            
        payload = jwt.decode(token_str, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        return username
    except JWTError:
        raise credentials_exception

SessionDep = Annotated[AsyncSession, Depends(get_db)]
CurrentUser = Annotated[str, Depends(get_current_user)]
