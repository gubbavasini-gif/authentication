from sqlalchemy import Column, String, Boolean, DateTime, Text, Integer, Date, DECIMAL
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.sql import func
import uuid

from app.core.database import Base


class VerificationReport(Base):

    __tablename__ = "verification_reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    verification_request_id = Column(UUID(as_uuid=True))
    property_id = Column(UUID(as_uuid=True))
    user_id = Column(UUID(as_uuid=True))

    report_type = Column(String(20))
    report_number = Column(String(50))

    property_identity_complete = Column(Boolean)
    ownership_verification_complete = Column(Boolean)
    legal_history_complete = Column(Boolean)
    compliance_status_complete = Column(Boolean)
    risk_assessment_complete = Column(Boolean)
    market_intelligence_complete = Column(Boolean)

    verification_completeness_score = Column(Integer)
    legal_risk_score = Column(Integer)

    overall_recommendation = Column(String(30))

    property_identity = Column(JSONB)
    ownership_details = Column(JSONB)
    legal_history = Column(JSONB)
    compliance_status = Column(JSONB)
    risk_factors = Column(JSONB)
    market_intelligence = Column(JSONB)

    recommendations = Column(Text)

    pdf_url = Column(Text)
    pdf_watermarked = Column(Boolean)
    pdf_file_size_bytes = Column(Integer)

    qr_code_url = Column(Text)
    digital_signature = Column(Text)

    price_paid = Column(DECIMAL(10,2))
    payment_id = Column(UUID(as_uuid=True))
    is_paid = Column(Boolean)

    is_shared = Column(Boolean)
    shared_with_emails = Column(ARRAY(Text))

    download_count = Column(Integer)
    last_accessed_at = Column(DateTime)

    generated_at = Column(DateTime)
    valid_until = Column(Date)

    is_expired = Column(Boolean)

    revision_number = Column(Integer)
    previous_report_id = Column(UUID(as_uuid=True))

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())