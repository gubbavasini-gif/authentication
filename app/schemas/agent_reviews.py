from pydantic import BaseModel, Field, field_validator
from uuid import UUID
from typing import Optional
from datetime import datetime


ALLOWED_TRANSACTION_TYPES = {"BUY", "SELL", "RENT", "LEASE"}


def clean_string(value: Optional[str]):
    if value is None:
        return value
    value = value.strip()
    return value if value else None


# =====================================================
# CREATE REVIEW
# =====================================================

class AgentReviewCreateSchema(BaseModel):

    agent_id: UUID
    property_id: UUID

    professionalism_rating: float = Field(..., ge=1, le=5)
    response_time_rating: float = Field(..., ge=1, le=5)
    transparency_rating: float = Field(..., ge=1, le=5)
    market_knowledge_rating: float = Field(..., ge=1, le=5)
    negotiation_skills_rating: float = Field(..., ge=1, le=5)

    review_title: Optional[str] = Field(None, max_length=255)
    review_text: Optional[str] = Field(None, max_length=2000)

    pros: Optional[str] = None
    cons: Optional[str] = None

    transaction_type: Optional[str] = None
    deal_closed: Optional[bool] = None

    deal_value: Optional[float] = Field(None, ge=0)

    is_verified_buyer: Optional[bool] = False

    @field_validator("review_title", "review_text", "pros", "cons", mode="before")
    @classmethod
    def clean_text(cls, v):
        return clean_string(v)

    @field_validator("transaction_type")
    @classmethod
    def validate_transaction_type(cls, v):

        if v is None:
            return v

        v = v.upper()

        if v not in ALLOWED_TRANSACTION_TYPES:
            raise ValueError(
                "transaction_type must be BUY, SELL, RENT, or LEASE"
            )

        return v


# =====================================================
# UPDATE REVIEW
# =====================================================

class AgentReviewUpdateSchema(BaseModel):

    professionalism_rating: Optional[float] = Field(None, ge=1, le=5)
    response_time_rating: Optional[float] = Field(None, ge=1, le=5)
    transparency_rating: Optional[float] = Field(None, ge=1, le=5)
    market_knowledge_rating: Optional[float] = Field(None, ge=1, le=5)
    negotiation_skills_rating: Optional[float] = Field(None, ge=1, le=5)

    review_title: Optional[str] = Field(None, max_length=255)
    review_text: Optional[str] = Field(None, max_length=2000)

    pros: Optional[str] = None
    cons: Optional[str] = None

    @field_validator("review_title", "review_text", "pros", "cons", mode="before")
    @classmethod
    def clean_text(cls, v):
        return clean_string(v)


# =====================================================
# RESPONSE SCHEMA
# =====================================================

class AgentReviewResponseSchema(BaseModel):

    id: UUID
    agent_id: UUID
    reviewer_user_id: UUID
    property_id: UUID

    overall_rating: float

    professionalism_rating: float
    response_time_rating: float
    transparency_rating: float
    market_knowledge_rating: float
    negotiation_skills_rating: float

    review_title: Optional[str]
    review_text: Optional[str]

    pros: Optional[str]
    cons: Optional[str]

    transaction_type: Optional[str]
    deal_closed: Optional[bool]

    deal_value: Optional[float]

    is_verified_buyer: Optional[bool]

    is_published: Optional[bool]
    is_flagged: Optional[bool]

    moderation_status: Optional[str]

    agent_response: Optional[str]

    created_at: Optional[datetime]

    class Config:
        from_attributes = True


# =====================================================
# RATING SUMMARY
# =====================================================

class AgentRatingSummarySchema(BaseModel):

    agent_id: UUID
    average_overall_rating: float
    average_professionalism: float
    average_response_time: float
    average_transparency: float
    average_market_knowledge: float
    average_negotiation_skills: float
    total_reviews: int