from pydantic import BaseModel
from uuid import UUID
from typing import List
from datetime import datetime


class PromoteProjectResponse(BaseModel):
    message: str
    payment_id: UUID


class PromotionProjectSchema(BaseModel):
    project_id: UUID
    project_name: str
    promoted_at: datetime


class MarketingPerformanceSchema(BaseModel):
    project_id: UUID
    total_leads: int
    converted_leads: int
    conversion_rate: float


class MarketingROISchema(BaseModel):
    project_id: UUID
    promotion_spend: float
    conversions: int
    roi_score: float
