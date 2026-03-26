import uuid
from sqlalchemy import (
    Column,
    String,
    Text,
    TIMESTAMP,
    Date,
    DECIMAL,
    Boolean,
    BigInteger,
    ForeignKey,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.sql import func

from app.core.database import Base


class DocumentVerification(Base):
    __tablename__ = "document_verification"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    verification_request_id = Column(UUID(as_uuid=True), nullable=False)
    property_id = Column(UUID(as_uuid=True), nullable=False)
    user_id = Column(UUID(as_uuid=True))

    document_type = Column(String(50))
    document_url = Column(Text)
    file_name = Column(String(255))
    file_size_bytes = Column(BigInteger)

    upload_date = Column(TIMESTAMP, server_default=func.now())

    ocr_provider = Column(String(50))
    ocr_confidence_score = Column(DECIMAL(5, 2))
    ocr_extracted_text = Column(Text)
    ocr_extracted_data = Column(JSONB)
    ocr_processed_at = Column(TIMESTAMP)

    sale_deed_number = Column(String(100))
    sale_deed_date = Column(Date)
    seller_name = Column(String(255))
    buyer_name = Column(String(255))
    consideration_amount = Column(DECIMAL(15, 2))
    stamp_duty_paid = Column(DECIMAL(15, 2))
    registration_office = Column(String(255))

    passbook_owner_name = Column(String(255))
    passbook_survey_number = Column(String(100))
    passbook_extent = Column(DECIMAL(10, 4))

    ec_period_from = Column(Date)
    ec_period_to = Column(Date)
    ec_transactions_count = Column(String)

    fraud_check_status = Column(String(30))
    fraud_detection_score = Column(DECIMAL(5, 2))
    fraud_flags = Column(ARRAY(String))

    document_creation_date = Column(TIMESTAMP)
    document_modification_date = Column(TIMESTAMP)

    metadata_analysis = Column(JSONB)
    tampering_detected = Column(Boolean)

    cross_verified_with_govt_data = Column(Boolean)
    data_match_percentage = Column(DECIMAL(5, 2))
    mismatches_found = Column(ARRAY(String))

    verification_status = Column(String(30))
    verified_by = Column(String(50))
    verified_at = Column(TIMESTAMP)

    notes = Column(Text)