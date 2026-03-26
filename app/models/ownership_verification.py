import uuid
from sqlalchemy import (
    Column,
    String,
    Text,
    Integer,
    Boolean,
    DECIMAL,
    TIMESTAMP,
    ForeignKey,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.sql import func

from app.core.database import Base


class OwnershipVerification(Base):
    __tablename__ = "ownership_verification"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    verification_request_id = Column(
        UUID(as_uuid=True),
        ForeignKey("verification_requests.id"),
        nullable=False,
    )

    property_id = Column(UUID(as_uuid=True), nullable=False)

    api_provider = Column(String(50))
    api_endpoint = Column(String(255))

    request_payload = Column(JSONB)
    response_payload = Column(JSONB)

    api_response_time_ms = Column(Integer)
    api_status_code = Column(Integer)

    pattadar_name = Column(String(255))
    father_husband_name = Column(String(255))
    total_extent_acres = Column(DECIMAL(10, 4))
    land_classification = Column(String(100))
    cultivator_status = Column(String(100))

    mortgage_flag = Column(Boolean)
    mortgage_details = Column(Text)

    pattadar_passbook_number = Column(String(100))
    last_updated_at_source = Column(TIMESTAMP)

    owner_name_match = Column(Boolean)
    owner_name_similarity_score = Column(DECIMAL(5, 2))

    survey_number_match = Column(Boolean)
    extent_match = Column(Boolean)

    verification_status = Column(String(30))
    verification_notes = Column(Text)

    flags = Column(ARRAY(String))

    verified_at = Column(TIMESTAMP, default=func.now())
    verified_by = Column(String(50))
