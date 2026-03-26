from pydantic import BaseModel, Field
from uuid import UUID
from typing import Optional
from decimal import Decimal
from datetime import datetime
from app.utils.enums import EscrowStatus


# ---------- CREATE ESCROW ----------

class EscrowCreateRequest(BaseModel):
    property_id: UUID
    buyer_user_id: UUID
    seller_user_id: UUID
    agent_user_id: Optional[UUID] = None
    token_amount: Decimal = Field(gt=0)


# ---------- ESCROW RESPONSE ----------

class EscrowResponse(BaseModel):
    id: UUID

    property_id: UUID
    buyer_user_id: UUID
    seller_user_id: UUID
    agent_user_id: Optional[UUID]

    token_amount: Decimal
    platform_fee_percentage: Optional[Decimal]
    platform_fee_amount: Optional[Decimal]

    status: str

    agreement_accepted_by_buyer: bool
    agreement_accepted_by_seller: bool
    agreement_accepted_at: Optional[datetime]

    is_disputed: bool
    dispute_reason: Optional[str]
    dispute_raised_at: Optional[datetime]
    dispute_resolved_at: Optional[datetime]

    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ---------- CONFIRM RESPONSE ----------

class ConfirmResponse(BaseModel):
    id: UUID
    status: str
    agreement_accepted_by_buyer: bool
    agreement_accepted_by_seller: bool

    class Config:
        from_attributes = True