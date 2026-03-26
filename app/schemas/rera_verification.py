from pydantic import BaseModel
from uuid import UUID
from datetime import date, datetime
from typing import Optional, Dict, List


class ReraVerificationCreate(BaseModel):
    verification_request_id: UUID
    property_id: UUID


class ReraVerificationResponse(BaseModel):
    id: UUID
    verification_request_id: UUID
    property_id: UUID

    rera_number: Optional[str]
    project_name: Optional[str]
    builder_name: Optional[str]

    rera_registration_status: Optional[str]
    compliance_score: Optional[int]

    verification_status: Optional[str]

    verified_at: Optional[datetime]

    class Config:
        from_attributes = True
