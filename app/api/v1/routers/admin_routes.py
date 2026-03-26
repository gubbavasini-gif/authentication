from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from datetime import datetime, timezone
from decimal import Decimal

from app.core.database import get_db
from app.models.escrow import EscrowTransaction
from app.schemas.dispute import AdminResolutionRequest
from app.utils.enums import EscrowStatus
from app.models.users import User, UserType
from app.utils.security import get_current_user
from app.services.escrow_service import EscrowService

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.post("/resolve/{escrow_id}")
async def resolve_dispute(
    escrow_id: UUID,
    request: AdminResolutionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Admin resolves escrow disputes
    """

    # 🔒 Admin check
    if current_user.user_type != UserType.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )

    # 🔒 Lock escrow row
    result = await db.execute(
        select(EscrowTransaction)
        .where(EscrowTransaction.id == escrow_id)
        .with_for_update()
    )

    escrow = result.scalar_one_or_none()

    if not escrow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Escrow not found"
        )

    if not escrow.is_disputed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Escrow is not under dispute"
        )

    # -------------------------
    # Partial settlement checks
    # -------------------------
    if request.action == "PARTIAL":

        if request.partial_amount is None:
            raise HTTPException(
                status_code=400,
                detail="Partial amount required"
            )

        if request.partial_amount <= Decimal("0"):
            raise HTTPException(
                status_code=400,
                detail="Partial amount must be greater than zero"
            )

        if request.partial_amount > escrow.token_amount:
            raise HTTPException(
                status_code=400,
                detail="Partial amount cannot exceed escrow amount"
            )

    # -------------------------
    # Apply resolution
    # -------------------------
    escrow.dispute_resolution = request.action
    escrow.dispute_resolved_at = datetime.now(timezone.utc)
    escrow.is_disputed = False

    if request.action == "RELEASE":
        await EscrowService.transition(
            escrow,
            EscrowStatus.RELEASED
        )

    elif request.action == "REFUND":
        await EscrowService.transition(
            escrow,
            EscrowStatus.REFUNDED
        )

    elif request.action == "PARTIAL":
        await EscrowService.transition(
            escrow,
            EscrowStatus.RESOLVED
        )

    else:
        raise HTTPException(
            status_code=400,
            detail="Invalid dispute resolution action"
        )

    await db.commit()
    await db.refresh(escrow)

    return {
        "message": "Dispute resolved successfully",
        "escrow_id": escrow.id,
        "new_status": escrow.status
    }