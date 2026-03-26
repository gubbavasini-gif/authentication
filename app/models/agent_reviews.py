from sqlalchemy import Column, String, Integer, Boolean, Text, TIMESTAMP, DECIMAL,Float,ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base
import uuid


class AgentReviews(Base):

    __tablename__ = "agent_reviews"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)


    agent_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False
        )

    property_id = Column(
        UUID(as_uuid=True),
        ForeignKey("property_listings.id"),
    nullable=False
    )

    reviewer_user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False
    )
    overall_rating = Column(DECIMAL(3, 2))

    professionalism_rating = Column(Float)
    response_time_rating = Column(Float)
    transparency_rating = Column(Float)
    market_knowledge_rating = Column(Float)
    negotiation_skills_rating = Column(Float)

    review_title = Column(String(255))
    review_text = Column(Text)

    pros = Column(Text)
    cons = Column(Text)

    transaction_type = Column(String(20))
    deal_closed = Column(Boolean)

    deal_value = Column(DECIMAL(15, 2))

    is_verified_buyer = Column(Boolean)

    is_published = Column(Boolean)
    is_flagged = Column(Boolean)

    flagged_reason = Column(Text)
    moderation_status = Column(String(20))

    agent_response = Column(Text)
    agent_responded_at = Column(TIMESTAMP)

    created_at = Column(TIMESTAMP)
    updated_at = Column(TIMESTAMP)