from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional


class ClauseCreate(BaseModel):
    clause_type: str
    state: str
    clause_text: str
    priority: int
    is_required: Optional[bool] = False
    is_active: Optional[bool] = True


class ClauseResponse(BaseModel):
    id: UUID
    clause_type: str
    state: str
    clause_text: str
    priority: int
    is_required: bool
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True