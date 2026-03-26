import uuid
from sqlalchemy import Column, String, TIMESTAMP, DECIMAL, Date
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy import ForeignKey

from app.core.database import Base


class Commissions(Base):
    __tablename__ = "commissions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # --------------------------------------------------
    # DEAL DETAILS
    # --------------------------------------------------
    transaction_type = Column(String(50))
    property_id = Column(UUID(as_uuid=True))
    deal_value = Column(DECIMAL(15, 2))

    # ✅ Foreign Key (correct)
    bid_id = Column(UUID(as_uuid=True), ForeignKey("bids.id"), unique=True)

    # --------------------------------------------------
    # PARTICIPANTS
    # --------------------------------------------------
    agent_user_id = Column(UUID(as_uuid=True))
    buyer_user_id = Column(UUID(as_uuid=True))
    seller_user_id = Column(UUID(as_uuid=True))
    builder_user_id = Column(UUID(as_uuid=True))

    # --------------------------------------------------
    # COMMISSION CALCULATION
    # --------------------------------------------------
    commission_percentage = Column(DECIMAL(5, 2))
    gross_commission_amount = Column(DECIMAL(15, 2))

    platform_commission_percentage = Column(DECIMAL(5, 2))
    platform_commission_amount = Column(DECIMAL(15, 2))

    agent_commission_amount = Column(DECIMAL(15, 2))

    # --------------------------------------------------
    # TAXES
    # --------------------------------------------------
    tds_percentage = Column(DECIMAL(5, 2))
    tds_amount = Column(DECIMAL(10, 2))

    gst_amount = Column(DECIMAL(10, 2))

    net_payout_to_agent = Column(DECIMAL(15, 2))

    # --------------------------------------------------
    # STATUS
    # --------------------------------------------------
    status = Column(String(30))

    approved_by = Column(UUID(as_uuid=True))
    approved_at = Column(TIMESTAMP)

    payout_date = Column(Date)
    payout_method = Column(String(30))
    payout_reference = Column(String(255))

    payment_id = Column(UUID(as_uuid=True))

    invoice_number = Column(String(100))
    invoice_url = Column(String)

    # --------------------------------------------------
    # SYSTEM
    # --------------------------------------------------
    created_at = Column(TIMESTAMP)
    updated_at = Column(TIMESTAMP)

    # ✅ Relationship (KEEP STRING → avoids circular import)
    bid = relationship("Bid", back_populates="commission", uselist=False)