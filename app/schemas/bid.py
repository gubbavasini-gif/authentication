from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class BidBase(BaseModel):
    bid_amount: float
    bid_message: Optional[str] = None
    experience_years: Optional[int] = None
    deals_closed_in_area: Optional[int] = None
    specialization_match_score: Optional[float] = None

class BidCreate(BidBase):
    pass

class BidResponse(BidBase):
    id: int
    lead_id: int
    agent_user_id: str | int
    status: str
    is_winner: bool
    payment_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True
