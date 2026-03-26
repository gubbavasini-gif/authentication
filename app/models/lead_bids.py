import uuid
from sqlalchemy import Column, String, Text, Integer, Boolean, DECIMAL, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base


class LeadBids(Base):
    __tablename__ = "lead_bids"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    lead_id = Column(UUID(as_uuid=True))
    agent_user_id = Column(UUID(as_uuid=True))

    bid_amount = Column(DECIMAL(10, 2))
    bid_message = Column(Text)

    experience_years = Column(Integer)
    deals_closed_in_area = Column(Integer)
    average_closure_time_days = Column(Integer)

    specialization_match_score = Column(Integer)

    status = Column(String(20))

    is_winner = Column(Boolean)

    accepted_at = Column(TIMESTAMP)

    payment_id = Column(UUID(as_uuid=True))

    created_at = Column(TIMESTAMP)
