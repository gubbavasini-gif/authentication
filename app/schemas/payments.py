from pydantic import BaseModel, Field
from uuid import UUID
from typing import Optional, Dict
from datetime import datetime


# -----------------------------------------------------
# CREATE PAYMENT (Internal use)
# -----------------------------------------------------

class PaymentCreateSchema(BaseModel):
    payment_type: str = Field(..., max_length=50)
    amount: float = Field(..., gt=0)
    currency: str = Field(default="INR", max_length=5)

    reference_id: UUID
    reference_type: str


# -----------------------------------------------------
# PAYMENT RESPONSE
# -----------------------------------------------------

class PaymentResponseSchema(BaseModel):
    id: UUID
    payment_type: str
    amount: float
    currency: str
    status: str
    reference_id: Optional[UUID]
    created_at: Optional[datetime]

    class Config:
        orm_mode = True
