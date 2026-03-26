import uuid
from sqlalchemy import (
    Column,
    String,
    Boolean,
    DateTime,
    Numeric,
    Text
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.core.database import Base


class EscrowTransaction(Base):
    __tablename__ = "escrow_transactions"

    # -------------------------------
    # Primary Key
    # -------------------------------
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # -------------------------------
    # Participants
    # -------------------------------
    buyer_user_id = Column(UUID(as_uuid=True), nullable=False)
    seller_user_id = Column(UUID(as_uuid=True), nullable=False)
    agent_user_id = Column(UUID(as_uuid=True), nullable=True)

    # -------------------------------
    # Property Reference
    # -------------------------------
    property_id = Column(UUID(as_uuid=True), nullable=False)

    # -------------------------------
    # Financial Details
    # -------------------------------
    token_amount = Column(Numeric(15, 2), nullable=False)

    platform_fee_percentage = Column(Numeric(5, 2), nullable=True)
    platform_fee_amount = Column(Numeric(10, 2), nullable=True)

    released_to_seller_amount = Column(Numeric(15, 2), nullable=True)
    refunded_to_buyer_amount = Column(Numeric(15, 2), nullable=True)

    refund_multiplier = Column(Numeric(3, 1), nullable=True)

    # -------------------------------
    # Agreement Tracking
    # -------------------------------
    agreement_accepted_by_buyer = Column(Boolean, default=False)
    agreement_accepted_by_seller = Column(Boolean, default=False)
    agreement_accepted_at = Column(DateTime(timezone=True), nullable=True)

    # -------------------------------
    # Status
    # -------------------------------
    status = Column(String(30), nullable=False)

    # -------------------------------
    # Deposit & Release Tracking
    # -------------------------------
    deposit_payment_id = Column(UUID(as_uuid=True), nullable=True)
    deposited_at = Column(DateTime(timezone=True), nullable=True)

    release_condition = Column(String(50), nullable=True)

    buyer_decision = Column(String(20), nullable=True)
    seller_decision = Column(String(20), nullable=True)

    buyer_decided_at = Column(DateTime(timezone=True), nullable=True)
    seller_decided_at = Column(DateTime(timezone=True), nullable=True)

    released_at = Column(DateTime(timezone=True), nullable=True)

    # -------------------------------
    # Dispute (Merged Into Same Table)
    # -------------------------------
    is_disputed = Column(Boolean, default=False)
    dispute_raised_by = Column(UUID(as_uuid=True), nullable=True)
    dispute_reason = Column(Text, nullable=True)
    dispute_raised_at = Column(DateTime(timezone=True), nullable=True)
    dispute_resolved_at = Column(DateTime(timezone=True), nullable=True)
    dispute_resolution = Column(Text, nullable=True)

    # -------------------------------
    # Verification Link
    # -------------------------------
    verification_report_id = Column(UUID(as_uuid=True), nullable=True)

    # -------------------------------
    # Audit
    # -------------------------------
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )