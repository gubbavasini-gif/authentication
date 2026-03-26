from pydantic import BaseModel, Field
from uuid import UUID
from typing import Optional, List
from datetime import datetime, date


# =====================================================
# CREATE REVIEW
# =====================================================

class BuilderReviewCreateSchema(BaseModel):

    builder_id: UUID
    project_id: UUID

    construction_quality_rating: float = Field(..., ge=1, le=5)
    timely_delivery_rating: float = Field(..., ge=1, le=5)
    customer_service_rating: float = Field(..., ge=1, le=5)
    value_for_money_rating: float = Field(..., ge=1, le=5)
    amenities_rating: float = Field(..., ge=1, le=5)

    review_title: Optional[str]
    review_text: Optional[str]

    pros: Optional[str]
    cons: Optional[str]

    unit_type: Optional[str]
    purchase_date: Optional[date]
    possession_date: Optional[date]

    was_delayed: Optional[bool]
    delay_months: Optional[int]

    is_verified_buyer: Optional[bool] = False

    photo_urls: Optional[List[str]] = []
    video_url: Optional[str]


# =====================================================
# RESPONSE
# =====================================================

class BuilderReviewResponseSchema(BaseModel):

    id: UUID
    builder_id: UUID
    project_id: UUID
    reviewer_user_id: UUID

    overall_rating: float = Field(..., ge=1, le=5)

    construction_quality_rating: float
    timely_delivery_rating: float
    customer_service_rating: float
    value_for_money_rating: float
    amenities_rating: float

    review_title: Optional[str]
    review_text: Optional[str]

    pros: Optional[str]
    cons: Optional[str]

    unit_type: Optional[str]
    purchase_date: Optional[date]
    possession_date: Optional[date]

    was_delayed: Optional[bool]
    delay_months: Optional[int]

    is_verified_buyer: Optional[bool]

    photo_urls: Optional[List[str]]
    video_url: Optional[str]

    is_published: Optional[bool]
    is_flagged: Optional[bool]
    moderation_status: Optional[str]

    builder_response: Optional[str]
    builder_responded_at: Optional[datetime]

    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


# =====================================================
# SUMMARY
# =====================================================

class BuilderRatingSummarySchema(BaseModel):

    builder_id: UUID
    average_overall_rating: float
    average_construction_quality: float
    average_timely_delivery: float
    average_customer_service: float
    average_value_for_money: float
    average_amenities: float
    total_reviews: int