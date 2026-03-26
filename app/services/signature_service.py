from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException
from uuid import UUID

from app.models.agreement import Agreement
from app.models.signature import Signature
from app.models.users import User


class SignatureService:

    @staticmethod
    async def sign_agreement(
        db: AsyncSession,
        agreement_id: UUID,
        role: str,
        current_user: User
    ):

        # Lock agreement row
        result = await db.execute(
            select(Agreement)
            .where(Agreement.id == agreement_id)
            .with_for_update()
        )

        agreement = result.scalar_one_or_none()

        if not agreement:
            raise HTTPException(404, "Agreement not found")

        # Validate role
        if role not in ["buyer", "seller"]:
            raise HTTPException(400, "Invalid signing role")

        user_id = current_user.id

        # Authorization
        if role == "buyer" and user_id != agreement.buyer_user_id:
            raise HTTPException(
                status_code=403,
                detail="Only assigned buyer can sign this agreement"
            )

        if role == "seller" and user_id != agreement.seller_user_id:
            raise HTTPException(
                status_code=403,
                detail="Only assigned seller can sign this agreement"
            )

        # Prevent duplicate signing
        result = await db.execute(
            select(Signature)
            .where(
                Signature.agreement_id == agreement_id,
                Signature.role == role
            )
        )

        existing = result.scalar_one_or_none()

        if existing:
            raise HTTPException(
                status_code=400,
                detail=f"{role.capitalize()} already signed"
            )

        # Create signature
        signature = Signature(
            agreement_id=agreement_id,
            signed_by=user_id,
            role=role
        )

        db.add(signature)

        await db.flush()

        # Check signatures
        result = await db.execute(
            select(Signature.role)
            .where(Signature.agreement_id == agreement_id)
        )

        roles_signed = [r[0] for r in result.all()]

        if "buyer" in roles_signed and "seller" in roles_signed:
            agreement.status = "SIGNED"
        else:
            agreement.status = "PARTIALLY_SIGNED"

        await db.commit()
        await db.refresh(agreement)

        return {
            "message": f"{role.capitalize()} signed successfully",
            "status": agreement.status
        }