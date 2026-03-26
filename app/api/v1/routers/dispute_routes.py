from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from datetime import datetime, timezone

from app.core.database import get_db
from app.models.escrow import EscrowTransaction
from app.schemas.dispute import DisputeCreateRequest
from app.utils.enums import EscrowStatus

from app.utils.security import get_current_user
from app.models.users import User

router = APIRouter(prefix="/disputes", tags=["Disputes"])


@router.post("/{escrow_id}")
async def raise_dispute(
    escrow_id: UUID,
    request: DisputeCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    escrow = await db.get(EscrowTransaction, escrow_id)

    if not escrow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Escrow not found"
        )

    # 🔒 Only buyer or seller allowed
    if current_user.id not in [escrow.buyer_user_id, escrow.seller_user_id]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only buyer or seller can raise dispute"
        )

    # ❌ Prevent dispute on finalized escrow
    if escrow.status in [
        EscrowStatus.RELEASED.value,
        EscrowStatus.REFUNDED.value,
        EscrowStatus.FORFEITED.value,
        EscrowStatus.RESOLVED.value
    ]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot dispute finalized escrow"
        )

    # ❌ Prevent duplicate disputes
    if escrow.is_disputed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Escrow already under dispute"
        )

    # ✅ Raise dispute
    escrow.is_disputed = True
    escrow.dispute_reason = request.dispute_reason
    escrow.dispute_raised_by = current_user.id
    escrow.dispute_raised_at = datetime.now(timezone.utc)
    escrow.status = EscrowStatus.DISPUTED.value

    await db.commit()
    await db.refresh(escrow)

    return {
        "success": True,
        "message": "Dispute raised successfully",
        "escrow_id": escrow.id,
        "status": escrow.status,
        "raised_by": current_user.id
    }