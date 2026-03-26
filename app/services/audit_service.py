from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime

from app.models.audit_trail import AuditTrail


class AuditService:

    @staticmethod
    async def log(
        db: AsyncSession,
        agreement_id: UUID,
        user_id: UUID,
        action: str
    ):
        """
        Create audit log entry.
        """

        audit = AuditTrail(
            agreement_id=agreement_id,
            user_id=user_id,
            action=action,
            created_at=datetime.utcnow()
        )

        db.add(audit)

        # flush so the ID is available without committing
        await db.flush()


    @staticmethod
    async def get_by_agreement(
        db: AsyncSession,
        agreement_id: UUID
    ):
        """
        Retrieve audit history for agreement.
        """

        result = await db.execute(
            select(AuditTrail)
            .where(AuditTrail.agreement_id == agreement_id)
            .order_by(AuditTrail.created_at.desc())
        )

        return result.scalars().all()