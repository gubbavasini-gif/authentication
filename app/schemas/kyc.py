
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime, date
from enum import Enum
from uuid import UUID
import uuid
import re


# =====================================================
# ENUMS
# =====================================================

class KYCLevel(str, Enum):
    BASIC = "basic"
    PROFESSIONAL = "professional"


class VerificationStatus(str, Enum):
    NOT_STARTED = "not_started"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


# =====================================================
# KYC UPLOAD RESPONSE
# =====================================================

class KycUploadResponse(BaseModel):

    message: str = Field(..., min_length=3, max_length=200)
    kyc_id: UUID

    # Optional future-safe fields
    status: Optional[str] = None
    document_type: Optional[str] = None

    @field_validator("message")
    @classmethod
    def clean_message(cls, v):
        v = v.strip()

        if not v:
            raise ValueError("Message cannot be empty")

        return v


# =====================================================
# BASIC KYC SCHEMAS
# =====================================================

class AadhaarVerificationRequest(BaseModel):

    aadhaar_number: str = Field(..., min_length=12, max_length=12)

    @field_validator("aadhaar_number")
    @classmethod
    def validate_aadhaar(cls, v):
        if not v.isdigit():
            raise ValueError("Aadhaar number must contain only digits")

        if v == "123456789012" or v.startswith("0000"):
            raise ValueError("Invalid Aadhaar number")

        return v


class PANVerificationRequest(BaseModel):

    pan_number: str = Field(..., min_length=10, max_length=10)

    @field_validator("pan_number")
    @classmethod
    def validate_pan(cls, v):
        v = v.upper()

        if not re.match(r"^[A-Z]{5}[0-9]{4}[A-Z]{1}$", v):
            raise ValueError("Invalid PAN format. Format: ABCDE1234F")

        return v


# =====================================================
# PROFESSIONAL KYC SCHEMAS
# =====================================================

class RERAVerificationRequest(BaseModel):

    rera_license_number: str = Field(..., description="RERA license number")
    rera_state: str = Field(..., description="State code (e.g., TS, AP, MH)")
    rera_expiry_date: Optional[date] = Field(
        None, description="License expiry date"
    )

    @field_validator("rera_state")
    @classmethod
    def validate_state(cls, v):
        v = v.upper()

        if len(v) > 5:
            raise ValueError("State code too long")

        return v


class GSTVerificationRequest(BaseModel):

    gst_number: str = Field(..., description="GST number")

    @field_validator("gst_number")
    @classmethod
    def validate_gst(cls, v):
        v = v.upper()

        if not re.match(
            r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$", v
        ):
            raise ValueError("Invalid GST format")

        return v


class CompanyRegistrationRequest(BaseModel):

    company_registration_number: str = Field(
        ..., description="Company registration number"
    )

    company_name: str = Field(
        ..., description="Registered company name"
    )


# =====================================================
# STATUS RESPONSE SCHEMAS
# =====================================================

class BasicKYCStatusResponse(BaseModel):

    aadhaar_verified: bool
    pan_verified: bool

    aadhaar_number: Optional[str] = None
    pan_number: Optional[str] = None

    aadhaar_document_url: Optional[str] = None
    pan_document_url: Optional[str] = None


class ProfessionalKYCStatusResponse(BaseModel):

    rera_verified: bool
    gst_verified: bool
    company_reg_verified: bool

    rera_license_number: Optional[str] = None
    rera_state: Optional[str] = None
    rera_expiry_date: Optional[date] = None

    gst_number: Optional[str] = None

    company_name: Optional[str] = None
    company_registration_number: Optional[str] = None


class KYCStatusResponse(BaseModel):

    kyc_level: str
    verification_status: str

    basic: BasicKYCStatusResponse
    professional: Optional[ProfessionalKYCStatusResponse] = None

    can_list_property: bool
    can_act_as_agent: bool = False
    can_act_as_builder: bool = False

    rejection_reason: Optional[str] = None


class KYCVerificationResponse(BaseModel):

    id: uuid.UUID
    user_id: uuid.UUID

    kyc_level: str
    verification_status: str

    basic: BasicKYCStatusResponse
    professional: Optional[ProfessionalKYCStatusResponse] = None

    created_at: datetime
    updated_at: datetime

    submitted_at: Optional[datetime] = None
    verified_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# =====================================================
# ADMIN SCHEMAS
# =====================================================

class AdminKYCVerificationSchema(BaseModel):

    id: uuid.UUID
    user_id: uuid.UUID

    user_name: Optional[str] = None
    user_email: Optional[str] = None
    user_type: Optional[str] = None

    kyc_level: str
    verification_status: str

    basic: BasicKYCStatusResponse
    professional: Optional[ProfessionalKYCStatusResponse] = None

    submitted_at: Optional[datetime] = None
    verified_at: Optional[datetime] = None
    verified_by: Optional[uuid.UUID] = None

    rejection_reason: Optional[str] = None

    class Config:
        from_attributes = True


class AdminPendingKYCSchema(BaseModel):

    id: uuid.UUID
    user_id: uuid.UUID

    user_name: Optional[str] = None
    user_email: Optional[str] = None
    user_type: Optional[str] = None

    kyc_level: str
    submitted_at: Optional[datetime] = None

    missing_documents: List[str] = []

    class Config:
        from_attributes = True


class AdminKYCVerifyRequest(BaseModel):

    verification_status: VerificationStatus
    rejection_reason: Optional[str] = Field(None, max_length=500)
