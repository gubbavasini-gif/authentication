from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.commissions import Commissions
from app.models.lead import Lead
from app.models.bid import Bid


class CommissionService:

    PLATFORM_COMMISSION_PERCENTAGE = Decimal("20.0")
    TDS_PERCENTAGE = Decimal("10.0")
    GST_PERCENTAGE = Decimal("18.0")

    @staticmethod
    async def create_marketplace_commission(
        db: AsyncSession,
        lead: Lead,
        winning_bid: Bid
    ) -> Commissions:
        """
        Creates commission record when an agent wins a lead marketplace bid.
        """

        # Validate relation
        if winning_bid.lead_id != lead.id:
            raise ValueError("Bid does not belong to this lead")

        deal_value = Decimal(str(winning_bid.bid_amount))

        # Platform commission logic
        platform_commission_amount = deal_value
        gross_commission = deal_value

        # Tax calculations
        tds_amount = (deal_value * CommissionService.TDS_PERCENTAGE) / Decimal("100")
        gst_amount = (deal_value * CommissionService.GST_PERCENTAGE) / Decimal("100")

        commission = Commissions(
            transaction_type="LEAD_MARKETPLACE",
            agent_user_id=winning_bid.agent_user_id,
            buyer_user_id=lead.buyer_user_id,
            bid_id=winning_bid.id,

            commission_percentage=float(CommissionService.PLATFORM_COMMISSION_PERCENTAGE),
            gross_commission_amount=gross_commission,

            platform_commission_percentage=100.0,
            platform_commission_amount=platform_commission_amount,

            agent_commission_amount=Decimal("0.0"),

            tds_percentage=float(CommissionService.TDS_PERCENTAGE),
            tds_amount=round(tds_amount, 2),

            gst_amount=round(gst_amount, 2),

            net_payout_to_agent=Decimal("0.0"),

            status="PAID",
            payment_id=winning_bid.payment_id,

            payout_date=datetime.now(timezone.utc)
        )

        db.add(commission)

        await db.commit()
        await db.refresh(commission)

        return commission


# --------------------------------------------------
# ADDITIONAL SERVICE FUNCTIONS (REQUIRED BY ROUTER)
# --------------------------------------------------

async def get_agent_commissions(db: AsyncSession, agent_id: UUID):
    result = await db.execute(
        select(Commissions).where(Commissions.agent_user_id == agent_id)
    )
    return result.scalars().all()


async def commission_summary(db: AsyncSession, agent_id: UUID):
    result = await db.execute(
        select(Commissions).where(Commissions.agent_user_id == agent_id)
    )
    commissions = result.scalars().all()

    total = sum([c.platform_commission_amount for c in commissions])

    return {
        "total_commission": total,
        "total_records": len(commissions)
    }


async def approve_commission(db: AsyncSession, commission_id: UUID, admin_id: UUID):
    result = await db.execute(
        select(Commissions).where(Commissions.id == commission_id)
    )
    commission = result.scalars().first()

    if not commission:
        return None

    commission.status = "APPROVED"

    await db.commit()
    await db.refresh(commission)

    return commission


async def initiate_commission_payment(db: AsyncSession, commission_id: UUID):
    result = await db.execute(
        select(Commissions).where(Commissions.id == commission_id)
    )
    commission = result.scalars().first()

    if not commission:
        return None

    commission.status = "PROCESSING"

    await db.commit()
    await db.refresh(commission)

    return commission


async def complete_payment(db: AsyncSession, payment_id: UUID):
    result = await db.execute(
        select(Commissions).where(Commissions.payment_id == payment_id)
    )
    commission = result.scalars().first()

    if not commission:
        return None

    commission.status = "PAID"

    await db.commit()
    await db.refresh(commission)

    return commission