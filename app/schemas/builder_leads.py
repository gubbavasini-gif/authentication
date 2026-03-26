from pydantic import BaseModel, Field, field_validator
from uuid import UUID
from typing import List, Optional
from datetime import datetime


# =====================================================
# CONSTANTS
# =====================================================

ALLOWED_LEAD_STATUSES = {
    "NEW",
    "CONTACTED",
    "SITE_VISIT",
    "NEGOTIATION",
    "CONVERTED",
    "LOST"
}


def clean_string(value: Optional[str]):
    if value is None:
        return value
    value = value.strip()
    return value if value else None


# =====================================================
# LEAD RESPONSE
# =====================================================

class BuilderLeadResponseSchema(BaseModel):

    id: UUID
    buyer_name: Optional[str]
    buyer_contact_masked: Optional[str]
    requirement_description: Optional[str]

    property_type: Optional[List[str]]

    budget_min: Optional[float] = Field(None, ge=0)
    budget_max: Optional[float] = Field(None, ge=0)

    preferred_localities: Optional[List[str]]

    status: Optional[str]

    created_at: Optional[datetime]

    # ---------- CLEANERS ----------

    @field_validator(
        "buyer_name",
        "buyer_contact_masked",
        "requirement_description",
        mode="before"
    )
    @classmethod
    def clean_text(cls, v):
        return clean_string(v)

    class Config:
        orm_mode = True


# =====================================================
# STATUS UPDATE
# =====================================================

class BuilderLeadStatusUpdateSchema(BaseModel):

    status: str = Field(..., min_length=3, max_length=30)

    @field_validator("status")
    @classmethod
    def validate_status(cls, v):
        v = v.upper()

        if v not in ALLOWED_LEAD_STATUSES:
            raise ValueError(
                f"Invalid status. Allowed values: {', '.join(ALLOWED_LEAD_STATUSES)}"
            )

        return v


# =====================================================
# DASHBOARD RESPONSE
# =====================================================

class BuilderLeadDashboardSchema(BaseModel):

    total_leads: int = Field(..., ge=0)
    new_leads: int = Field(..., ge=0)
    contacted: int = Field(..., ge=0)
    site_visits: int = Field(..., ge=0)
    converted: int = Field(..., ge=0)
    lost: int = Field(..., ge=0)

    conversion_rate: float = Field(..., ge=0, le=100)
