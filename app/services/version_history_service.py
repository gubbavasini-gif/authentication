from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, asc
from fastapi import HTTPException
from uuid import UUID

from app.models.agreement_version import AgreementVersion
from app.models.agreement import Agreement
from app.models.users import User


class VersionHistoryService:

    # --------------------------------
    # Latest Version
    # --------------------------------
    @staticmethod
    async def get_latest_version(
        db: AsyncSession,
        agreement_id: UUID,
        current_user: User
    ):

        # Validate agreement
        result = await db.execute(
            select(Agreement).where(Agreement.id == agreement_id)
        )

        agreement = result.scalar_one_or_none()

        if not agreement:
            raise HTTPException(
                status_code=404,
                detail="Agreement not found"
            )

        # Authorization
        if current_user.user_type != "ADMIN":
            if current_user.id not in [
                agreement.buyer_user_id,
                agreement.seller_user_id
            ]:
                raise HTTPException(
                    status_code=403,
                    detail="Access denied"
                )

        # Fetch latest version
        result = await db.execute(
            select(AgreementVersion)
            .where(AgreementVersion.agreement_id == agreement_id)
            .order_by(desc(AgreementVersion.version_number))
            .limit(1)
        )

        version = result.scalar_one_or_none()

        if not version:
            raise HTTPException(
                status_code=404,
                detail="No versions found for this agreement"
            )

        return version


    # --------------------------------
    # Full Version History
    # --------------------------------
    @staticmethod
    async def get_version_history(
        db: AsyncSession,
        agreement_id: UUID,
        current_user: User
    ):

        # Validate agreement
        result = await db.execute(
            select(Agreement).where(Agreement.id == agreement_id)
        )

        agreement = result.scalar_one_or_none()

        if not agreement:
            raise HTTPException(
                status_code=404,
                detail="Agreement not found"
            )

        # Authorization
        if current_user.user_type != "ADMIN":
            if current_user.id not in [
                agreement.buyer_user_id,
                agreement.seller_user_id
            ]:
                raise HTTPException(
                    status_code=403,
                    detail="Access denied"
                )

        result = await db.execute(
            select(AgreementVersion)
            .where(AgreementVersion.agreement_id == agreement_id)
            .order_by(asc(AgreementVersion.version_number))
        )

        versions = result.scalars().all()

        if not versions:
            raise HTTPException(
                status_code=404,
                detail="No version history found for this agreement"
            )

        return versions