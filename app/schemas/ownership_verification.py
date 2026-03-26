from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional, List, Dict
from decimal import Decimal

class OwnershipVerificationCreate(BaseModel):
    verification_request_id: UUID
    property_id: UUID

class OwnershipVerificationResponse(BaseModel):
    id: UUID
    verification_request_id: UUID
    property_id: UUID

    api_provider: Optional[str]
    api_endpoint: Optional[str]

    request_payload: Optional[Dict]
    response_payload: Optional[Dict]

    pattadar_name: Optional[str]
    father_husband_name: Optional[str]

    total_extent_acres: Optional[Decimal]
    land_classification: Optional[str]
    cultivator_status: Optional[str]

    mortgage_flag: Optional[bool]

    owner_name_match: Optional[bool]
    owner_name_similarity_score: Optional[Decimal]

    verification_status: Optional[str]

    verified_at: Optional[datetime]

    class Config:
        from_attributes = True
