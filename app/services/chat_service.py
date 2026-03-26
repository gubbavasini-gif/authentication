from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException

from app.models.message import Message
from app.models.lead import Lead
from app.models.bid import Bid
from app.models.users import User
from app.schemas.message import MessageCreate


class ChatService:

    @staticmethod
    async def send_message(
        db: AsyncSession,
        lead_id: int,
        current_user: User,
        message_in: MessageCreate
    ) -> Message:

        # 🔹 Check Lead
        result = await db.execute(
            select(Lead).where(Lead.id == lead_id)
        )

        lead = result.scalars().first()

        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found")

        # 🔒 Only buyer or winning agent can chat
        allowed_users = [lead.buyer_user_id]

        if lead.awarded_to_agent_id:
            allowed_users.append(lead.awarded_to_agent_id)

        if current_user.id not in allowed_users:
            raise HTTPException(
                status_code=403,
                detail="You are not allowed to chat in this lead"
            )

        # 🔹 Determine recipient
        recipient_id = (
            lead.awarded_to_agent_id
            if current_user.id == lead.buyer_user_id
            else lead.buyer_user_id
        )

        # 🔹 Create Message
        message = Message(
            conversation_id=message_in.conversation_id,
            sender_id=current_user.id,   # 🔐 from auth
            recipient_id=recipient_id,
            lead_id=lead_id,
            property_id=message_in.property_id,
            message_text=message_in.message_text
        )

        db.add(message)

        await db.commit()
        await db.refresh(message)

        return message


    @staticmethod
    async def get_messages(
        db: AsyncSession,
        lead_id: int,
        current_user: User,
        skip: int = 0,
        limit: int = 50
    ) -> list[Message]:

        # 🔹 Validate lead access
        result = await db.execute(
            select(Lead).where(Lead.id == lead_id)
        )

        lead = result.scalars().first()

        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found")

        allowed_users = [lead.buyer_user_id]

        if lead.awarded_to_agent_id:
            allowed_users.append(lead.awarded_to_agent_id)

        if current_user.id not in allowed_users:
            raise HTTPException(
                status_code=403,
                detail="You are not allowed to view messages"
            )

        result = await db.execute(
            select(Message)
            .where(Message.lead_id == lead_id)
            .order_by(Message.sent_at.asc())
            .offset(skip)
            .limit(limit)
        )

        return list(result.scalars().all())


    @staticmethod
    async def create_system_message(
        db: AsyncSession,
        lead_id: int,
        text: str
    ):

        message = Message(
            sender_id=0,  # system
            recipient_id=0,
            lead_id=lead_id,
            message_text=text
        )

        db.add(message)

        await db.commit()
