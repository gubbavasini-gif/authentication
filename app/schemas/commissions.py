from pydantic import BaseModel
from uuid import UUID
from typing import Optional
from datetime import datetime, date


class CommissionResponseSchema(BaseModel):

    id: UUID
    property_id: UUID

    deal_value: float

    gross_commission_amount: float
    platform_commission_amount: float
    agent_commission_amount: float

    tds_amount: Optional[float]
    gst_amount: Optional[float]

    net_payout_to_agent: float

    status: str
    payout_date: Optional[date]

    created_at: Optional[datetime]

    class Config:
        orm_mode = True


class CommissionSummarySchema(BaseModel):

    total_earned: float
    pending_amount: float
    total_transactions: int
