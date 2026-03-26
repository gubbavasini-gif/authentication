import uuid
from sqlalchemy import (
    Column,
    String,
    Text,
    Integer,
    Boolean,
    DECIMAL,
    Date,
    TIMESTAMP,
    ForeignKey,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.sql import func

from app.core.database import Base


class EncumbranceVerification(Base):
    __tablename__ = "encumbrance_verification"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    verification_request_id = Column(
        UUID(as_uuid=True),
        ForeignKey("verification_requests.id"),
        nullable=False,
    )

    property_id = Column(UUID(as_uuid=True), nullable=False)

    survey_number = Column(String(100))
    registration_district = Column(String(100))
    sub_registrar_office = Column(String(100))

    verification_period_years = Column(Integer)

    from_date = Column(Date)
    to_date = Column(Date)

    response_payload = Column(JSONB)

    total_transactions_found = Column(Integer)
    transactions = Column(JSONB)

    last_sale_deed_date = Column(Date)
    last_sale_value = Column(DECIMAL(15, 2))

    active_mortgages = Column(Integer)
    mortgage_amount = Column(DECIMAL(15, 2))
    lender_details = Column(Text)

    suspicious_transaction_frequency = Column(Boolean)
    pending_litigations = Column(Boolean)
    encumbrances_found = Column(Boolean)

    ec_status = Column(String(30))
    status_description = Column(Text)

    flags = Column(ARRAY(String))

    verified_at = Column(TIMESTAMP, server_default=func.now())
