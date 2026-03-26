import uuid
from sqlalchemy import Column, String, Integer, Boolean, Text, Date, TIMESTAMP,Float
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from app.core.database import Base


class BuilderReviews(Base):
    __tablename__ = "builder_reviews"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    builder_id = Column(UUID(as_uuid=True))
    project_id = Column(UUID(as_uuid=True))
    reviewer_user_id = Column(UUID(as_uuid=True))

    overall_rating = Column(Float)

    construction_quality_rating = Column(Float)
    timely_delivery_rating = Column(Float)
    customer_service_rating = Column(Float)
    value_for_money_rating = Column(Float)
    amenities_rating = Column(Float)

    review_title = Column(String(255))
    review_text = Column(Text)

    pros = Column(Text)
    cons = Column(Text)

    unit_type = Column(String(50))
    purchase_date = Column(Date)
    possession_date = Column(Date)

    was_delayed = Column(Boolean)
    delay_months = Column(Integer)

    is_verified_buyer = Column(Boolean)

    photo_urls = Column(ARRAY(Text))
    video_url = Column(Text)

    is_published = Column(Boolean)
    is_flagged = Column(Boolean)
    moderation_status = Column(String(20))

    builder_response = Column(Text)
    builder_responded_at = Column(TIMESTAMP)

    created_at = Column(TIMESTAMP)
    updated_at = Column(TIMESTAMP)
