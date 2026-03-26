from uuid import UUID
from pydantic import BaseModel


class AuditTrailResponse(BaseModel):
    id: UUID
    agreement_id: UUID
    action: str

    class Config:
        from_attributes = True