from pydantic import BaseModel, Field, field_validator
from uuid import UUID


class LeadBidCreateSchema(BaseModel):

    lead_id: UUID

    bid_amount: float = Field(
        ...,
        gt=0,
        description="Bid amount must be greater than 0"
    )

    bid_message: str = Field(
        ...,
        min_length=10,
        max_length=500,
        description="Message explaining why the agent is suitable"
    )

    experience_years: int = Field(
        ...,
        ge=0,
        le=50,
        description="Years of experience"
    )

    deals_closed_in_area: int = Field(
        ...,
        ge=0,
        le=1000,
        description="Number of deals closed in the same locality"
    )

    average_closure_time_days: int = Field(
        ...,
        ge=1,
        le=365,
        description="Average time taken to close deals"
    )

    specialization_match_score: int = Field(
        ...,
        ge=0,
        le=100,
        description="Match score between agent specialization and lead"
    )


    # Optional extra validation example
    @field_validator("bid_message")
    def clean_message(cls, value):
        value = value.strip()

        if len(value.split()) < 3:
            raise ValueError("Bid message must contain at least 3 words")

        return value