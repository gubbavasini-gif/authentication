from pydantic import BaseModel
from datetime import datetime
from uuid import UUID


class AgreementVersionResponse(BaseModel):
    id: UUID
    agreement_id: UUID
    version_number: int
    docx_path: str
    pdf_path: str
    created_at: datetime

    class Config:
        from_attributes = True