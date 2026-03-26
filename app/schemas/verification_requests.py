from pydantic import BaseModel, Field, validator
from uuid import UUID
from typing import Optional, List
from datetime import datetime


# =====================================================
# ALLOWED MODULES
# =====================================================

ALLOWED_MODULES = {
    "ownership",
    "encumbrance",
    "rera",
    "municipal",
    "utility",
}


# =====================================================
# CREATE VERIFICATION REQUEST
# =====================================================

class VerificationRequestCreateSchema(BaseModel):

    property_id: UUID
    request_type: str

    state: str = Field(..., max_length=20)
    district: str
    mandal: str
    village: str

    survey_number: str

    priority: Optional[int] = 1

    modules_requested: List[str]

    # -----------------------------
    # MODULE VALIDATION
    # -----------------------------
    @validator("modules_requested")
    def validate_modules(cls, modules):

        if not modules:
            raise ValueError("At least one module must be requested")

        invalid = [m for m in modules if m not in ALLOWED_MODULES]

        if invalid:
            raise ValueError(
                f"Invalid modules: {invalid}. "
                f"Allowed: {list(ALLOWED_MODULES)}"
            )

        return modules


# =====================================================
# RESPONSE SCHEMA
# =====================================================

class VerificationRequestResponseSchema(BaseModel):

    id: UUID
    property_id: Optional[UUID]
    user_id: Optional[UUID]

    request_type: Optional[str]

    state: Optional[str]
    district: Optional[str]
    mandal: Optional[str]
    village: Optional[str]
    survey_number: Optional[str]

    status: Optional[str]
    priority: Optional[int]

    modules_requested: Optional[List[str]]
    modules_completed: Optional[List[str]]
    modules_failed: Optional[List[str]]

    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    processing_time_seconds: Optional[int]

    assigned_to_reviewer: Optional[UUID]

    overall_verification_status: Optional[str]
    verification_score: Optional[int]
    risk_level: Optional[str]

    report_generated: Optional[bool]
    report_pdf_url: Optional[str]
    report_type: Optional[str]
    report_price: Optional[float]

    error_messages: Optional[List[str]]

    retry_count: Optional[int]
    max_retries: Optional[int]

    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    class Config:
        orm_mode = True