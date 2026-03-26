from pydantic import BaseModel, field_validator, model_validator
from datetime import date
from typing import Optional
import re


# =====================================================
# BUILDER RERA SUBMIT SCHEMA
# =====================================================

class BuilderReraSchema(BaseModel):

    rera_registration_number: str
    rera_state: str

    rera_registration_date: date
    rera_expiry_date: date

    is_rera_compliant: bool = True

    # ---------- FIELD VALIDATION ----------

    @field_validator("rera_registration_number")
    @classmethod
    def validate_rera_number(cls, v):
        v = v.strip().upper()

        # Generic Indian RERA format
        pattern = r"^[A-Z0-9\-\/]{6,25}$"

        if not re.match(pattern, v):
            raise ValueError("Invalid RERA registration number")

        return v

    @field_validator("rera_state")
    @classmethod
    def validate_state(cls, v):
        v = v.strip().upper()

        if len(v) not in (2, 3, 5):
            raise ValueError("Invalid RERA state code")

        return v

    # ---------- CROSS FIELD VALIDATION ----------

    @model_validator(mode="after")
    def validate_dates(self):

        if self.rera_expiry_date <= self.rera_registration_date:
            raise ValueError(
                "RERA expiry date must be after registration date"
            )

        return self


# =====================================================
# RERA STATUS RESPONSE
# =====================================================

class BuilderReraStatusSchema(BaseModel):

    rera_registration_number: str
    rera_state: str

    rera_expiry_date: date
    is_rera_compliant: bool

    compliance_violations: Optional[int]

    class Config:
        orm_mode = True
