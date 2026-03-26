from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class MessageBase(BaseModel):
    message_text: str
    conversation_id: Optional[str] = None
    property_id: Optional[int] = None

class MessageCreate(MessageBase):
    sender_id: str | int
    recipient_id: str | int

class MessageResponse(MessageBase):
    id: int
    sender_id: str | int
    recipient_id: str | int
    lead_id: int
    sent_at: datetime

    class Config:
        from_attributes = True
