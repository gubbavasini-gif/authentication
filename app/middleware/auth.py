from fastapi import Request, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.utils.security import verify_token
from sqlalchemy.orm import Session
from app.models.session import UserSession
from app.core.database import get_db
import logging
from datetime import datetime
logger = logging.getLogger(__name__)

class JWTBearer(HTTPBearer):
    async def __call__(self, request: Request):
        credentials: HTTPAuthorizationCredentials = await super().__call__(request)
        if not credentials:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authorization header"
            )
        if credentials.scheme != "Bearer":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication scheme"
            )
        payload = verify_token(credentials.credentials)
        if not payload or payload.get("type") != "access":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token"
            )
        db = next(get_db())
        session = db.query(UserSession).filter(
            UserSession.user_id == payload.get("sub"),
            UserSession.access_token_hash == credentials.credentials[-64:],  
            UserSession.is_active == True,
            UserSession.expires_at > datetime.utcnow()
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session expired or invalid"
            )
        session.last_activity_at = datetime.utcnow()
        db.commit()
        request.state.user_id = payload.get("sub")
        request.state.user_type = payload.get("user_type")
        request.state.session_id = str(session.id)
        return credentials.credentials
def require_user_type(user_type: str):
    """Decorator to require specific user type"""
    def decorator(func):
        async def wrapper(request: Request, *args, **kwargs):
            if request.state.user_type != user_type:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Requires {user_type} privileges"
                )
            return await func(request, *args, **kwargs)
        return wrapper
    return decorator