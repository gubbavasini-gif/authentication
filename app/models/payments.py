import uuid
from sqlalchemy import Column, String, Text, TIMESTAMP, DECIMAL
from sqlalchemy.dialects.postgresql import UUID, JSONB, INET
from app.core.database import Base


class Payments(Base):
    __tablename__ = "payments"

    # --------------------------------------------------
    # PRIMARY
    # --------------------------------------------------
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    user_id = Column(UUID(as_uuid=True))

    # --------------------------------------------------
    # PAYMENT BASIC DETAILS
    # --------------------------------------------------
    payment_type = Column(String(50))
    amount = Column(DECIMAL(15, 2))
    currency = Column(String(5))

    payment_gateway = Column(String(30))
    gateway_transaction_id = Column(String(255))
    gateway_order_id = Column(String(255))

    payment_method = Column(String(30))
    payment_method_details = Column(JSONB)

    status = Column(String(30))
    failure_reason = Column(Text)

    # --------------------------------------------------
    # REFERENCES
    # --------------------------------------------------
    reference_id = Column(UUID(as_uuid=True))
    reference_type = Column(String(50))
    property_id = Column(UUID(as_uuid=True))

    # --------------------------------------------------
    # TIMELINES
    # --------------------------------------------------
    initiated_at = Column(TIMESTAMP)
    completed_at = Column(TIMESTAMP)
    failed_at = Column(TIMESTAMP)
    refunded_at = Column(TIMESTAMP)

    # --------------------------------------------------
    # REFUNDS
    # --------------------------------------------------
    refund_amount = Column(DECIMAL(15, 2))
    refund_reference = Column(String(255))
    refund_reason = Column(Text)

    # --------------------------------------------------
    # FINANCIAL BREAKDOWN
    # --------------------------------------------------
    gst_amount = Column(DECIMAL(10, 2))
    platform_fee = Column(DECIMAL(10, 2))
    payment_gateway_fee = Column(DECIMAL(10, 2))
    net_amount = Column(DECIMAL(15, 2))

    # --------------------------------------------------
    # INVOICE
    # --------------------------------------------------
    invoice_number = Column(String(100))
    invoice_url = Column(Text)
    invoice_generated_at = Column(TIMESTAMP)

    # --------------------------------------------------
    # SECURITY / AUDIT
    # --------------------------------------------------
    ip_address = Column(INET)
    user_agent = Column(Text)

    # --------------------------------------------------
    # SYSTEM
    # --------------------------------------------------
    created_at = Column(TIMESTAMP)
    updated_at = Column(TIMESTAMP)
