from typing import Optional
import uuid

from sqlalchemy import String, Integer, Float, Boolean, ForeignKey, Column
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base
from app.models.lead import Lead
from app.models.commissions import Commissions


class Bid(Base):
    __tablename__ = "bids"

    # Primary Key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    # Foreign Key
    lead_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("platform_leads.id")
    )

    agent_user_id: Mapped[str] = mapped_column(String(50))

    # Bid Details
    bid_amount: Mapped[float] = mapped_column(Float)
    bid_message: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Matching Metrics
    experience_years: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    deals_closed_in_area: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    specialization_match_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Status
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE")
    is_winner: Mapped[bool] = mapped_column(Boolean, default=False)
    payment_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    __table_args__ = {"extend_existing": True}

    # Relationships
    lead: Mapped[Lead] = relationship(Lead, back_populates="bids")

    commission: Mapped[Optional[Commissions]] = relationship(
        Commissions,
        back_populates="bid",
        uselist=False
    )