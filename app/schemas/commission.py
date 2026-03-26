from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class CommissionBase(BaseModel):
    transaction_type: str = "LEAD_MARKETPLACE"
    property_id: Optional[int] = None
    deal_value: Optional[float] = None
    agent_user_id: str | int
    buyer_user_id: Optional[str] = None
    commission_percentage: float
    gross_commission_amount: float
    platform_commission_percentage: float
    platform_commission_amount: float
    agent_commission_amount: float
    tds_percentage: float
    tds_amount: float
    gst_amount: float
    net_payout_to_agent: float
    status: str

class CommissionResponse(CommissionBase):
    id: int
    bid_id: int
    payment_id: Optional[int] = None
    payout_date: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True
