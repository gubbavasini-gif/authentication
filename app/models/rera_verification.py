import uuid
from sqlalchemy import (
    Column,
    String,
    Integer,
    Date,
    TIMESTAMP,
    DECIMAL,
    Text,
    ForeignKey,
    Boolean,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.sql import func

from app.core.database import Base


class ReraVerification(Base):
    __tablename__ = "rera_verification"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    verification_request_id = Column(
        UUID(as_uuid=True),
        ForeignKey("verification_requests.id"),
        nullable=False,
    )

    property_id = Column(UUID(as_uuid=True), nullable=False)

    project_id = Column(UUID(as_uuid=True))

    rera_number = Column(String(100))
    rera_state = Column(String(20))

    project_name = Column(String(255))
    builder_name = Column(String(255))
    builder_rera_number = Column(String(100))

    api_provider = Column(String(50))
    response_payload = Column(JSONB)

    project_type = Column(String(50))

    total_units = Column(Integer)
    sold_units = Column(Integer)
    available_units = Column(Integer)

    project_area_sqft = Column(DECIMAL(15, 2))

    rera_registration_status = Column(String(30))

    registration_date = Column(Date)
    expiry_date = Column(Date)

    project_completion_date = Column(Date)
    actual_completion_date = Column(Date)

    escrow_account_active = Column(Boolean)
    quarterly_reports_filed = Column(Boolean)

    buyer_complaints_count = Column(Integer)
    violation_count = Column(Integer)

    violations_description = Column(Text)

    compliance_score = Column(Integer)

    verification_status = Column(String(30))

    risk_flags = Column(ARRAY(String))

    verified_at = Column(TIMESTAMP, server_default=func.now())
