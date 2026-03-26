import uuid
from datetime import datetime
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.commissions import Commissions
from app.models.payments import Payments


# =====================================================
# COMMISSION CALCULATION ENGINE
# =====================================================

async def create_commission_record(
    db: AsyncSession,
    *,
    agent_id,
    buyer_id,
    builder_id,
    property_id,
    deal_value: float
):

    if deal_value <= 0:
        raise HTTPException(
            status_code=400,
            detail="Deal value must be greater than zero"
        )

    commission_percentage = 2.0
    platform_percentage = 20.0
    tds_percentage = 10.0
    gst_percentage = 18.0

    gross_commission = deal_value * (commission_percentage / 100)
    platform_amount = gross_commission * (platform_percentage / 100)
    agent_amount = gross_commission - platform_amount
    tds_amount = agent_amount * (tds_percentage / 100)
    gst_amount = agent_amount * (gst_percentage / 100)
    net_payout = agent_amount - tds_amount

    commission = Commissions(
        id=uuid.uuid4(),
        transaction_type="PROPERTY_SALE",
        property_id=property_id,
        deal_value=deal_value,

        agent_user_id=agent_id,
        buyer_user_id=buyer_id,
        builder_user_id=builder_id,

        commission_percentage=commission_percentage,
        gross_commission_amount=gross_commission,

        platform_commission_percentage=platform_percentage,
        platform_commission_amount=platform_amount,

        agent_commission_amount=agent_amount,

        tds_percentage=tds_percentage,
        tds_amount=tds_amount,
        gst_amount=gst_amount,

        net_payout_to_agent=net_payout,

        status="PENDING",
        created_at=datetime.utcnow()
    )

    db.add(commission)
    await db.commit()
    await db.refresh(commission)

    return commission


# =====================================================
# APPROVE COMMISSION (ADMIN)
# =====================================================

async def approve_commission(db: AsyncSession, commission_id, approver_id):

    result = await db.execute(
        select(Commissions).where(Commissions.id == commission_id)
    )
    commission = result.scalars().first()

    if not commission:
        raise HTTPException(
            status_code=404,
            detail="Commission record not found"
        )

    if commission.status != "PENDING":
        raise HTTPException(
            status_code=400,
            detail="Only pending commissions can be approved"
        )

    commission.status = "APPROVED"
    commission.approved_by = approver_id
    commission.approved_at = datetime.utcnow()

    await db.commit()
    await db.refresh(commission)

    return commission


# =====================================================
# CREATE PAYMENT FOR COMMISSION (PHASE 3)
# =====================================================

async def initiate_commission_payment(db: AsyncSession, commission_id):

    result = await db.execute(
        select(Commissions).where(Commissions.id == commission_id)
    )
    commission = result.scalars().first()

    if not commission:
        raise HTTPException(
            status_code=404,
            detail="Commission record not found"
        )

    if commission.status != "APPROVED":
        raise HTTPException(
            status_code=400,
            detail="Commission must be approved before initiating payment"
        )

    payment = Payments(
        id=uuid.uuid4(),
        user_id=commission.agent_user_id,
        payment_type="COMMISSION_PAYOUT",
        amount=commission.net_payout_to_agent,
        currency="INR",
        payment_gateway="MANUAL",
        status="INITIATED",
        reference_id=commission.id,
        reference_type="COMMISSION",
        initiated_at=datetime.utcnow(),
        created_at=datetime.utcnow()
    )

    db.add(payment)

    commission.payment_id = payment.id

    await db.commit()
    await db.refresh(payment)

    return payment


# =====================================================
# MARK PAYMENT SUCCESS → AUTO PAY COMMISSION
# =====================================================

async def complete_payment(db: AsyncSession, payment_id):

    result = await db.execute(
        select(Payments).where(Payments.id == payment_id)
    )
    payment = result.scalars().first()

    if not payment:
        raise HTTPException(
            status_code=404,
            detail="Payment record not found"
        )

    if payment.status == "SUCCESS":
        raise HTTPException(
            status_code=400,
            detail="Payment already completed"
        )

    payment.status = "SUCCESS"
    payment.completed_at = datetime.utcnow()

    commission_result = await db.execute(
        select(Commissions).where(
            Commissions.id == payment.reference_id
        )
    )

    commission = commission_result.scalars().first()

    if commission:
        commission.status = "PAID"
        commission.payout_date = datetime.utcnow().date()

    await db.commit()

    return payment


# =====================================================
# AGENT COMMISSIONS
# =====================================================

async def get_agent_commissions(db: AsyncSession, agent_id):

    result = await db.execute(
        select(Commissions).where(
            Commissions.agent_user_id == agent_id
        )
    )

    commissions = result.scalars().all()

    if not commissions:
        raise HTTPException(
            status_code=404,
            detail="No commissions found for this agent"
        )

    return commissions


# =====================================================
# EARNINGS SUMMARY
# =====================================================

async def commission_summary(db: AsyncSession, agent_id):

    result = await db.execute(
        select(Commissions).where(
            Commissions.agent_user_id == agent_id
        )
    )

    commissions = result.scalars().all()

    if not commissions:
        return {
            "total_earned": 0,
            "pending_amount": 0,
            "total_transactions": 0
        }

    total_earned = sum(
        c.net_payout_to_agent for c in commissions
        if c.status == "PAID"
    )

    pending_amount = sum(
        c.net_payout_to_agent for c in commissions
        if c.status in ["PENDING", "APPROVED"]
    )

    return {
        "total_earned": float(total_earned),
        "pending_amount": float(pending_amount),
        "total_transactions": len(commissions)
    }