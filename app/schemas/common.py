from pydantic import BaseModel
from uuid import UUID
from datetime import datetime


class BaseResponse(BaseModel):
    message: str


class IDResponse(BaseModel):
    id: UUID
