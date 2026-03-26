from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime

class LeadBase(BaseModel):
    buyer_name: Optional[str] = None
    is_anonymous: bool = False
    requirement_description: Optional[str] = None
    property_type: List[str]
    budget_min: float
    budget_max: float
    preferred_localities: List[str]
    bedrooms: str | int | None = None
    min_area_sqft: Optional[float] = None
    max_area_sqft: Optional[float] = None
    timeframe_urgency: str = "NORMAL"

class LeadCreate(LeadBase):
    buyer_user_id: Optional[str] = None
    buyer_phone: str
    buyer_email: EmailStr

class LeadResponse(LeadBase):
    id: int
    buyer_user_id: Optional[str] = None
    buyer_contact_masked: Optional[str] = None
    profile_completeness: float
    quality_score: float
    final_price: float
    status: str
    bidding_ends_at: Optional[datetime] = None
    bids_count: int
    contact_unlocked: bool
    created_at: datetime

    class Config:
        from_attributes = True
