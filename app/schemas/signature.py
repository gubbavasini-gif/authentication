from pydantic import BaseModel
from uuid import UUID
from datetime import datetime


class SignatureRequest(BaseModel):
    user_id: UUID


class SignatureResponse(BaseModel):
    message: str
    status: str