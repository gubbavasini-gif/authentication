import uuid
from sqlalchemy import Column, String, Boolean, Text, Integer, DECIMAL, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from app.core.database import Base


class Leads(Base):
    __tablename__ = "leads"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    buyer_user_id = Column(UUID(as_uuid=True))

    buyer_name = Column(String(255))
    buyer_contact_masked = Column(String(20))

    is_anonymous = Column(Boolean)

    requirement_description = Column(Text)

    property_type = Column(ARRAY(Text))

    budget_min = Column(DECIMAL(15, 2))
    budget_max = Column(DECIMAL(15, 2))

    preferred_localities = Column(ARRAY(Text))

    bedrooms = Column(String(20))

    min_area_sqft = Column(DECIMAL(10, 2))
    max_area_sqft = Column(DECIMAL(10, 2))

    other_requirements = Column(Text)

    quality_score = Column(Integer)

    has_verified_budget = Column(Boolean)
    has_loan_preapproval = Column(Boolean)

    timeframe_urgency = Column(String(20))

    profile_completeness = Column(Integer)

    base_price = Column(DECIMAL(10, 2))
    quality_multiplier = Column(DECIMAL(3, 2))
    final_price = Column(DECIMAL(10, 2))

    status = Column(String(30))

    max_agents_to_contact = Column(Integer)

    bidding_ends_at = Column(TIMESTAMP)

    matched_properties = Column(ARRAY(UUID(as_uuid=True)))
    matched_agents = Column(ARRAY(UUID(as_uuid=True)))

    awarded_to_agent_id = Column(UUID(as_uuid=True))
    awarded_at = Column(TIMESTAMP)

    award_payment_id = Column(UUID(as_uuid=True))

    contact_unlocked = Column(Boolean)
    contact_unlocked_at = Column(TIMESTAMP)

    buyer_phone = Column(String(15))
    buyer_email = Column(String(255))

    views_count = Column(Integer)
    bids_count = Column(Integer)

    created_at = Column(TIMESTAMP)
    expires_at = Column(TIMESTAMP)
    updated_at = Column(TIMESTAMP)
