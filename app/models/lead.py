import uuid
from typing import List, Optional
from datetime import datetime

from sqlalchemy import String, Integer, Boolean, Float, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class Lead(Base):
    __tablename__ = "platform_leads"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    # Buyer Info
    buyer_user_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    buyer_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    buyer_phone: Mapped[str] = mapped_column(String(500))
    buyer_email: Mapped[str] = mapped_column(String(500))
    buyer_contact_masked: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_anonymous: Mapped[bool] = mapped_column(Boolean, default=False)

    # Requirement Details
    requirement_description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    property_type: Mapped[List[str]] = mapped_column(JSON)
    budget_min: Mapped[float] = mapped_column(Float)
    budget_max: Mapped[float] = mapped_column(Float)
    preferred_localities: Mapped[List[str]] = mapped_column(JSON)
    bedrooms: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    min_area_sqft: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    max_area_sqft: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    timeframe_urgency: Mapped[str] = mapped_column(String(50), default="NORMAL")

    # Scoring & Pricing
    profile_completeness: Mapped[float] = mapped_column(Float, default=0.0)
    has_verified_budget: Mapped[bool] = mapped_column(Boolean, default=False)
    has_loan_preapproval: Mapped[bool] = mapped_column(Boolean, default=False)
    quality_score: Mapped[float] = mapped_column(Float, default=0.0)
    quality_multiplier: Mapped[float] = mapped_column(Float, default=1.0)
    base_price: Mapped[float] = mapped_column(Float, default=0.0)
    final_price: Mapped[float] = mapped_column(Float, default=0.0)

    # Status & Bidding
    status: Mapped[str] = mapped_column(String(20), default="OPEN")
    bidding_ends_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    max_agents_to_contact: Mapped[int] = mapped_column(Integer, default=5)
    bids_count: Mapped[int] = mapped_column(Integer, default=0)
    matched_agents: Mapped[List[int]] = mapped_column(JSON, default=list)

    # Awarding info
    awarded_to_agent_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    awarded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    award_payment_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Contact Unlock
    contact_unlocked: Mapped[bool] = mapped_column(Boolean, default=False)
    contact_unlocked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = {"extend_existing": True}

    # ✅ FIXED RELATIONSHIPS
    bids: Mapped[List["Bid"]] = relationship(
        "Bid",
        back_populates="lead",
        cascade="all, delete-orphan"
    )

    messages: Mapped[List["Message"]] = relationship(
        "Message",
        back_populates="lead",
        cascade="all, delete-orphan"
    )