import uuid
from sqlalchemy import Column, String, ForeignKey, Numeric, Integer, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class Agreement(Base):
    __tablename__ = "agreements"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Buyer
    buyer_user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    # Seller
    seller_user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    # ✅ REPLACED property_id → listing_id
    listing_id = Column(
        UUID(as_uuid=True),
        ForeignKey("property_listings.id", ondelete="CASCADE"),
        nullable=False
    )

    # Financial
    total_price = Column(Numeric(12, 2), nullable=False)
    token_amount = Column(Numeric(12, 2), nullable=False)

    state = Column(String, nullable=False)

    # Status
    status = Column(String, default="DRAFT", nullable=False)
    version = Column(Integer, default=1, nullable=False)

    # Files
    docx_path = Column(String, nullable=True)
    pdf_path = Column(String, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    # ======================
    # Relationships
    # ======================

    buyer = relationship("User", foreign_keys=[buyer_user_id])
    seller = relationship("User", foreign_keys=[seller_user_id])

    # ✅ FIXED relationship name
    listing = relationship(
        "PropertyListing",
        back_populates="agreements"
    )

    audit_trails = relationship(
        "AuditTrail",
        back_populates="agreement",
        cascade="all, delete-orphan"
    )

    versions = relationship(
        "AgreementVersion",
        back_populates="agreement",
        cascade="all, delete-orphan"
    )

    signatures = relationship(
        "Signature",
        backref="agreement",
        cascade="all, delete-orphan"
    )