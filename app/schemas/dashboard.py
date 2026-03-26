from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from uuid import UUID


# =====================================================
# PROFILE INFO
# =====================================================

class ProfileInfo(BaseModel):

    agent_id: UUID
    company_name: Optional[str]

    badges: List[str] = Field(default_factory=list)

    is_active: bool

    average_rating: float = Field(..., ge=0, le=5)
    total_reviews: int = Field(..., ge=0)

    total_deals_closed: int = Field(..., ge=0)

    @field_validator("badges")
    @classmethod
    def normalize_badges(cls, v):
        return [badge.upper() for badge in v]


# =====================================================
# PERFORMANCE INFO
# =====================================================

class PerformanceInfo(BaseModel):

    total_assigned_leads: int = Field(..., ge=0)
    responded_leads: int = Field(..., ge=0)
    converted_leads: int = Field(..., ge=0)

    response_rate: float = Field(..., ge=0, le=100)
    conversion_rate: float = Field(..., ge=0, le=100)


# =====================================================
# RECENT REVIEWS
# =====================================================

class RecentReview(BaseModel):

    reviewer: UUID
    rating: float = Field(..., ge=1, le=5)
    review_title: Optional[str]


# =====================================================
# DASHBOARD RESPONSE
# =====================================================

class DashboardSchema(BaseModel):

    profile: ProfileInfo
    performance: PerformanceInfo
    recent_reviews: List[RecentReview] = Field(default_factory=list)