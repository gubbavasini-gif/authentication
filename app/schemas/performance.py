from pydantic import BaseModel, Field, field_validator, model_validator
from typing import List
from datetime import date
from uuid import UUID
import re


# =====================================================
# AGENT PERFORMANCE SUMMARY
# =====================================================

class AgentPerformanceSchema(BaseModel):

    total_assigned_leads: int = Field(..., ge=0)
    responded_leads: int = Field(..., ge=0)
    converted_leads: int = Field(..., ge=0)
    response_rate: float = Field(..., ge=0, le=100)
    conversion_rate: float = Field(..., ge=0, le=100)


# =====================================================
# PERFORMANCE DATE RANGE
# =====================================================

class PerformanceRangeSchema(BaseModel):

    from_date: date
    to_date: date

    @model_validator(mode="after")
    def validate_dates(self):
        if self.from_date > self.to_date:
            raise ValueError("from_date cannot be greater than to_date")
        return self


# =====================================================
# MONTHLY PERFORMANCE
# =====================================================

class MonthlyPerformanceSchema(BaseModel):

    month: str
    assigned: int = Field(..., ge=0)
    responded: int = Field(..., ge=0)
    converted: int = Field(..., ge=0)

    @field_validator("month")
    @classmethod
    def validate_month(cls, v):
        # Accept formats like Month-1 ... Month-12
        if not re.match(r"^Month-(1[0-2]|[1-9])$", v):
            raise ValueError("Invalid month format. Use Month-1 to Month-12")
        return v


# =====================================================
# LEADERBOARD
# =====================================================

class LeaderboardSchema(BaseModel):

    agent_id: UUID

    converted_leads: int = Field(..., ge=0)

    response_rate: float = Field(..., ge=0, le=100)
    conversion_rate: float = Field(..., ge=0, le=100)
