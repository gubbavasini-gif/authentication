from uuid import UUID
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agreement import Agreement
from app.models.listing import PropertyListing   # ✅ ADD THIS


class AgreementService:

    @staticmethod
    async def get_agreement_by_id(
        db: AsyncSession,
        agreement_id: UUID,
        user_id: UUID
    ):
        """
        Fetch agreement if the user is part of it.
        """

        result = await db.execute(
            select(Agreement).where(
                Agreement.id == agreement_id,
                or_(
                    Agreement.buyer_user_id == user_id,
                    Agreement.seller_user_id == user_id
                )
            )
        )

        return result.scalar_one_or_none()

    @staticmethod
    async def get_all_agreements(
        db: AsyncSession,
        user_id: UUID
    ):
        """
        Fetch all agreements where the user is buyer or seller.
        """

        result = await db.execute(
            select(Agreement).where(
                or_(
                    Agreement.buyer_user_id == user_id,
                    Agreement.seller_user_id == user_id
                )
            )
        )

        return result.scalars().all()

    # ✅ NEW METHOD (IMPORTANT)
    @staticmethod
    async def create_agreement(
        db: AsyncSession,
        data,
        user_id: UUID
    ):
        """
        Create agreement with listing validation
        """

        # ✅ 1. Validate listing exists
        listing = await db.get(PropertyListing, data.listing_id)

        if not listing:
            raise Exception("Listing not found")

        # ✅ 2. Optional: check seller ownership
        if listing.seller_id != data.seller_user_id:
            raise Exception("Seller does not own this listing")

        # ✅ 3. Create agreement
        agreement = Agreement(
            buyer_user_id=data.buyer_user_id,
            seller_user_id=data.seller_user_id,
            listing_id=data.listing_id,   # ✅ FIXED
            total_price=data.total_price,
            token_amount=data.token_amount,
            state=data.state
        )

        db.add(agreement)
        await db.commit()
        await db.refresh(agreement)

        return agreement