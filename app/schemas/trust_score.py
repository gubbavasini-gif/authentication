from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from uuid import UUID


# =====================================================
# TRUST SCORE RESPONSE
# =====================================================

class TrustScoreResponseSchema(BaseModel):

    agent_id: UUID

    average_rating: float = Field(..., ge=0, le=5)

    response_rate: float = Field(..., ge=0, le=100)
    conversion_rate: float = Field(..., ge=0, le=100)

    badges: Optional[List[str]] = Field(default_factory=list)

    is_active: bool

    trust_score: float = Field(..., ge=0, le=100)

    # optional future-safe explanation
    reason: Optional[str] = None

    # ---------- NORMALIZATION ----------

    @field_validator("badges")
    @classmethod
    def normalize_badges(cls, v):
        if not v:
            return []
        return [badge.upper() for badge in v]
