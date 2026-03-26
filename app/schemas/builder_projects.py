from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator
from uuid import UUID
from typing import Optional, List
from datetime import date
import re


# =====================================================
# CONSTANTS
# =====================================================

ALLOWED_PROJECT_STATUS = {
    "PLANNED",
    "LAUNCHED",
    "UNDER_CONSTRUCTION",
    "READY_TO_MOVE",
    "COMPLETED",
    "ON_HOLD"
}

def clean_text(value: Optional[str]):
    if value is None:
        return value
    value = value.strip()
    return value if value else None


# =====================================================
# CREATE PROJECT
# =====================================================

class BuilderProjectCreateSchema(BaseModel):

    builder_id: UUID
    
    project_name: str
    project_type: str
    description: str

    rera_number: str
    rera_registration_date: Optional[date]
    rera_expiry_date: Optional[date]

    address: str
    city: str
    state: str

    total_units: int = Field(..., gt=0)
    sold_units: int = Field(0, ge=0)
    available_units: int = Field(..., ge=0)

    project_area_sqft: float = Field(..., gt=0)

    project_start_date: Optional[date]
    expected_completion_date: Optional[date]

    project_status: str

    starting_price: float = Field(..., gt=0)
    price_range_min: float = Field(..., gt=0)
    price_range_max: float = Field(..., gt=0)

    amenities: List[str] = []
    images: List[str] = []

    brochure_url: Optional[HttpUrl]
    video_url: Optional[HttpUrl]

    escrow_account_active: bool = False
    quarterly_reports_filed: bool = False

    # ---------- FIELD VALIDATIONS ----------

    @field_validator(
        "project_name",
        "project_type",
        "description",
        "address",
        "city",
        "state",
        mode="before"
    )
    @classmethod
    def clean_strings(cls, v):
        return clean_text(v)

    @field_validator("project_status")
    @classmethod
    def validate_status(cls, v):
        v = v.upper()
        if v not in ALLOWED_PROJECT_STATUS:
            raise ValueError(
                f"Invalid project status. Allowed: {', '.join(ALLOWED_PROJECT_STATUS)}"
            )
        return v

    @field_validator("rera_number")
    @classmethod
    def validate_rera(cls, v):
        pattern = r"^[A-Z0-9\-\/]{6,25}$"
        if not re.match(pattern, v.upper()):
            raise ValueError("Invalid RERA number format")
        return v.upper()

    # ---------- CROSS FIELD VALIDATIONS ----------

    @model_validator(mode="after")
    def validate_business_rules(self):

        # Units logic
        if self.sold_units + self.available_units > self.total_units:
            raise ValueError(
                "sold_units + available_units cannot exceed total_units"
            )

        # Price logic
        if self.price_range_min > self.price_range_max:
            raise ValueError("price_range_min cannot exceed price_range_max")

        if not (
            self.price_range_min
            <= self.starting_price
            <= self.price_range_max
        ):
            raise ValueError(
                "starting_price must be within price range"
            )

        # Date logic
        if (
            self.rera_registration_date
            and self.rera_expiry_date
            and self.rera_expiry_date < self.rera_registration_date
        ):
            raise ValueError("RERA expiry must be after registration date")

        if (
            self.project_start_date
            and self.expected_completion_date
            and self.expected_completion_date < self.project_start_date
        ):
            raise ValueError(
                "Completion date must be after project start date"
            )

        return self


# =====================================================
# UPDATE PROJECT
# =====================================================

class BuilderProjectUpdateSchema(BaseModel):

    project_name: Optional[str]
    project_type: Optional[str]
    description: Optional[str]

    project_status: Optional[str]

    sold_units: Optional[int] = Field(None, ge=0)
    available_units: Optional[int] = Field(None, ge=0)

    starting_price: Optional[float] = Field(None, gt=0)

    amenities: Optional[List[str]]
    images: Optional[List[str]]

    brochure_url: Optional[HttpUrl]
    video_url: Optional[HttpUrl]

    @field_validator("project_status")
    @classmethod
    def validate_status(cls, v):
        if v:
            v = v.upper()
            if v not in ALLOWED_PROJECT_STATUS:
                raise ValueError("Invalid project status")
        return v


# =====================================================
# RESPONSE
# =====================================================

class BuilderProjectResponseSchema(BaseModel):

    id: UUID
    project_name: str
    rera_number: str
    city: str
    state: str
    project_status: str
    available_units: int
    starting_price: float

    class Config:
        orm_mode = True


# =====================================================
# PROJECT RERA UPDATE
# =====================================================

class ProjectReraUpdateSchema(BaseModel):

    rera_registration_date: Optional[date]
    rera_expiry_date: Optional[date]

    @model_validator(mode="after")
    def validate_rera_dates(self):

        if (
            self.rera_registration_date
            and self.rera_expiry_date
            and self.rera_expiry_date < self.rera_registration_date
        ):
            raise ValueError(
                "RERA expiry date must be after registration date"
            )

        return self

class ProjectReraStatusSchema(BaseModel):

    id: UUID
    rera_number: Optional[str]
    rera_registration_date: Optional[date]
    rera_expiry_date: Optional[date]

    class Config:
        orm_mode = True
