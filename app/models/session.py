from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey,Text
from sqlalchemy.dialects.postgresql import UUID, JSONB, INET
from sqlalchemy.sql import func
import uuid
from app.core.database import Base
import enum

class DeviceType(str, enum.Enum):
    MOBILE = "mobile"
    WEB = "web"
    TABLET = "tablet"
    DESKTOP = "desktop"

class Platform(str, enum.Enum):
    IOS = "ios"
    ANDROID = "android"
    WEB = "web"

class UserSession(Base):
    __tablename__ = "user_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    access_token_hash = Column(String(255), nullable=False)
    refresh_token_hash = Column(String(255), nullable=False)
    device_type = Column(String(50), nullable=False, default=DeviceType.MOBILE.value)
    device_id = Column(String(255), nullable=False)
    device_name = Column(String(255), nullable=True)
    platform = Column(String(20), nullable=False, default=Platform.WEB.value)
    app_version = Column(String(20), nullable=True)
    ip_address = Column(INET, nullable=True)
    user_agent = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    expires_at = Column(DateTime, nullable=False)  # Access token expiry
    refresh_expires_at = Column(DateTime, nullable=False)  # Refresh token expiry
    last_activity_at = Column(DateTime, server_default=func.now())
    is_active = Column(Boolean, default=True)
    revoked_at = Column(DateTime, nullable=True)
    revocation_reason = Column(Text, nullable=True)
    location_data = Column(JSONB, nullable=True)
    
    def __repr__(self):
        return f"<UserSessions(id={self.id}, user_id={self.user_id}, device_id={self.device_id})>"