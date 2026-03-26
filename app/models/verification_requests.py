import uuid
from sqlalchemy import (
    Column,
    String,
    Integer,
    Boolean,
    Text,
    TIMESTAMP,
    DECIMAL
)
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from app.core.database import Base


class VerificationRequests(Base):
    __tablename__ = "verification_requests"

    # -------------------------------------------------
    # BASIC INFO
    # -------------------------------------------------
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    property_id = Column(UUID(as_uuid=True))
    user_id = Column(UUID(as_uuid=True))

    request_type = Column(String(50))

    state = Column(String(20))
    district = Column(String(100))
    mandal = Column(String(100))
    village = Column(String(100))
    survey_number = Column(String(100))

    status = Column(String(30))
    priority = Column(Integer)

    # -------------------------------------------------
    # MODULE TRACKING
    # -------------------------------------------------
    modules_requested = Column(ARRAY(Text))
    modules_completed = Column(ARRAY(Text))
    modules_failed = Column(ARRAY(Text))
    modules_pending = Column(ARRAY(String), default=[])

    # -------------------------------------------------
    # PROCESSING TIMELINE
    # -------------------------------------------------
    started_at = Column(TIMESTAMP)
    completed_at = Column(TIMESTAMP)
    processing_time_seconds = Column(Integer)

    assigned_to_reviewer = Column(UUID(as_uuid=True))

    # -------------------------------------------------
    # FINAL VERIFICATION RESULT
    # -------------------------------------------------
    overall_verification_status = Column(String(30))
    verification_score = Column(Integer)
    risk_level = Column(String(20))

    # -------------------------------------------------
    # REPORT
    # -------------------------------------------------
    report_generated = Column(Boolean)
    report_pdf_url = Column(Text)
    report_type = Column(String(20))
    report_price = Column(DECIMAL(10, 2))

    # -------------------------------------------------
    # ERROR + RETRY SYSTEM
    # -------------------------------------------------
    error_messages = Column(ARRAY(Text))

    retry_count = Column(Integer)
    max_retries = Column(Integer)

    # -------------------------------------------------
    # AUDIT
    # -------------------------------------------------
    created_at = Column(TIMESTAMP)
    updated_at = Column(TIMESTAMP)
