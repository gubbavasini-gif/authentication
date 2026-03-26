from pydantic import BaseModel
from uuid import UUID
from datetime import datetime


class AgreementVersionBase(BaseModel):
    agreement_id: UUID
    version_number: int
    docx_path: str
    pdf_path: str


class AgreementVersionCreate(AgreementVersionBase):
    pass


class AgreementVersionResponse(AgreementVersionBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True