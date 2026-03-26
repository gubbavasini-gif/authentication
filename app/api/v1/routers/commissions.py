from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.database import get_db
from app.utils.security import get_current_user
from app.models.users import User

from app.services.platform_commission_service import (
    get_agent_commissions,
    commission_summary,
    approve_commission,
    initiate_commission_payment,
    complete_payment
)

router = APIRouter(prefix="/commissions", tags=["Commission Management"])


# ---------------------------------------------------
# ROLE CHECKS
# ---------------------------------------------------

async def get_current_agent(
    current_user: User = Depends(get_current_user)
):
    if current_user.user_type != "agent":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only agents can access this resource"
        )
    return current_user


async def get_current_admin(
    current_user: User = Depends(get_current_user)
):
    if current_user.user_type != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can perform this action"
        )
    return current_user


# --------------------------------------------------
# AGENT COMMISSIONS
# --------------------------------------------------

@router.get("/me")
async def my_commissions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_agent)
):
    return await get_agent_commissions(db, current_user.id)


# --------------------------------------------------
# EARNINGS SUMMARY
# --------------------------------------------------

@router.get("/me/summary")
async def my_earnings_summary(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_agent)
):
    return await commission_summary(db, current_user.id)


# --------------------------------------------------
# APPROVE COMMISSION (ADMIN)
# --------------------------------------------------

@router.patch("/{commission_id}/approve")
async def approve(
    commission_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):

    commission = await approve_commission(
        db,
        commission_id,
        current_user.id
    )

    if not commission:
        raise HTTPException(status_code=404, detail="Commission not found")

    return {"message": "Commission approved"}


# --------------------------------------------------
# INITIATE PAYMENT (ADMIN)
# --------------------------------------------------

@router.post("/{commission_id}/initiate-payment")
async def initiate_payment(
    commission_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):

    payment = await initiate_commission_payment(db, commission_id)

    if not payment:
        raise HTTPException(status_code=404, detail="Commission not found")

    return {
        "message": "Payment initiated",
        "payment_id": payment.id
    }


# --------------------------------------------------
# PAYMENT SUCCESS (WEBHOOK / ADMIN)
# --------------------------------------------------

@router.post("/payment/{payment_id}/success")
async def payment_success(
    payment_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):

    payment = await complete_payment(db, payment_id)

    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")

    return {"message": "Commission payout completed"}