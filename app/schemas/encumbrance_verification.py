from pydantic import BaseModel
from uuid import UUID
from datetime import date, datetime
from typing import Optional, Dict, List
from decimal import Decimal


class EncumbranceVerificationCreate(BaseModel):
    verification_request_id: UUID
    property_id: UUID


class EncumbranceVerificationResponse(BaseModel):
    id: UUID
    verification_request_id: UUID
    property_id: UUID

    survey_number: Optional[str]
    registration_district: Optional[str]

    total_transactions_found: Optional[int]
    active_mortgages: Optional[int]

    encumbrances_found: Optional[bool]
    ec_status: Optional[str]

    verified_at: Optional[datetime]

    class Config:
        from_attributes = True
