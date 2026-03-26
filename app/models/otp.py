from sqlalchemy import Column, String, Boolean, Integer, DateTime, Enum, Text
from sqlalchemy.dialects.postgresql import UUID, INET
from sqlalchemy.sql import func
import uuid
from app.core.database import Base
import enum

class IdentifierType(str, enum.Enum):
    PHONE = "phone"
    EMAIL = "email"

class OTPType(str, enum.Enum):
    REGISTRATION = "registration"
    LOGIN = "login"
    FORGOT_PASSWORD = "forgot_password"
    CHANGE_PHONE = "change_phone"
    CHANGE_EMAIL = "change_email"

class OTPVerification(Base):
    __tablename__ = "otp_verification"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    identifier = Column(String(255), nullable=False, index=True)
    identifier_type = Column(String(10), nullable=False)
    otp_code = Column(String(10), nullable=False)
    otp_hash = Column(String(255), nullable=False)
    user_id = Column(UUID(as_uuid=True), nullable=True)
    is_verified = Column(Boolean, default=False)
    attempts = Column(Integer, default=0)
    max_attempts = Column(Integer, default=5)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    ip_address = Column(INET, nullable=True)
    user_agent = Column(Text, nullable=True)
    device_fingerprint = Column(String(255), nullable=True)
    
    def __repr__(self):
        return f"<OTPVerification(id={self.id}, identifier={self.identifier})>"