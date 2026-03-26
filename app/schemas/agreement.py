from pydantic import BaseModel
from uuid import UUID
from decimal import Decimal
from typing import Optional
from datetime import datetime


class AgreementBase(BaseModel):
    buyer_user_id: UUID
    seller_user_id: UUID
    
    # ✅ FIXED
    listing_id: UUID
    
    total_price: Decimal
    token_amount: Decimal
    state: str


class AgreementCreate(AgreementBase):
    pass


class AgreementUpdate(BaseModel):
    total_price: Optional[Decimal] = None
    token_amount: Optional[Decimal] = None
    state: Optional[str] = None
    status: Optional[str] = None


class AgreementResponse(AgreementBase):
    id: UUID
    status: str
    version: int
    docx_path: Optional[str] = None
    pdf_path: Optional[str] = None
    buyer_signed: Optional[bool] = False
    seller_signed: Optional[bool] = False
    created_at: datetime

    class Config:
        from_attributes = True