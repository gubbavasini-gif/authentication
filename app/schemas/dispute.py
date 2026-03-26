from pydantic import BaseModel, Field
from uuid import UUID
from typing import Optional
from app.utils.enums import AdminAction


# ---------- RAISE DISPUTE ----------

class DisputeCreateRequest(BaseModel):
    dispute_reason: str = Field(min_length=5)
    dispute_raised_by: UUID


# ---------- ADMIN RESOLUTION ----------

class AdminResolutionRequest(BaseModel):
    action: AdminAction  # RELEASE / REFUND / PARTIAL
    partial_amount: Optional[int] = None
    resolution_note: Optional[str] = None
