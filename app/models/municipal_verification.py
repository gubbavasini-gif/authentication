import uuid
from sqlalchemy import Column, String, Text, TIMESTAMP
from sqlalchemy.dialects.postgresql import JSONB, UUID, ARRAY
from sqlalchemy.sql import func

from app.core.database import Base


class MunicipalVerification(Base):
    __tablename__ = "municipal_verification"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    verification_request_id = Column(UUID(as_uuid=True), nullable=False)
    property_id = Column(UUID(as_uuid=True), nullable=False)

    authority = Column(String(50))
    approval_status = Column(String(30))

    flags = Column(ARRAY(String))
    notes = Column(Text)

    response_payload = Column(JSONB)
    

    verified_at = Column(TIMESTAMP, server_default=func.now())