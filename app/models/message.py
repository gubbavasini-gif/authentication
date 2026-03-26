from typing import Optional
from datetime import datetime
import uuid

from sqlalchemy import String, Integer, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class Message(Base):
    __tablename__ = "messages"

    # Primary Key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    conversation_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    sender_id: Mapped[str] = mapped_column(String(50))
    recipient_id: Mapped[str] = mapped_column(String(50))

    # ✅ Correct Foreign Key
    lead_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("platform_leads.id")
    )

    property_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Message
    message_text: Mapped[str] = mapped_column(String(1000))
    sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    __table_args__ = {"extend_existing": True}

    # ✅ FIX (add class name string explicitly)
    lead: Mapped["Lead"] = relationship(
        "Lead",
        back_populates="messages"
    )