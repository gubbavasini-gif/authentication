from uuid import UUID
from pydantic import BaseModel


class AgreementVersionResponse(BaseModel):
    id: UUID
    agreement_id: UUID
    version_number: int
    docx_path: str
    pdf_path: str

    class Config:
        from_attributes = True