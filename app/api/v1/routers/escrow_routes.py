from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import datetime, timezone

from app.core.database import get_db
from app.models.escrow import EscrowTransaction
from app.schemas.escrow import EscrowCreateRequest, EscrowResponse, ConfirmResponse
from app.utils.enums import EscrowStatus
from app.services.escrow_service import EscrowService

from app.utils.security import get_current_user
from app.models.users import User, UserType

router = APIRouter(prefix="/escrow", tags=["Escrow"])


# ----------------------------------
# Create Escrow (Buyer only)
# ----------------------------------
@router.post("/create", response_model=EscrowResponse)
async def create_escrow(
    request: EscrowCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    if current_user.user_type != UserType.BUYER.value:
        raise HTTPException(403, "Only buyers can create escrow")

    escrow = EscrowTransaction(
        property_id=request.property_id,
        buyer_user_id=current_user.id,
        seller_user_id=request.seller_user_id,
        agent_user_id=request.agent_user_id,
        token_amount=request.token_amount,
        status=EscrowStatus.CREATED.value,
        agreement_accepted_by_buyer=False,
        agreement_accepted_by_seller=False,
        is_disputed=False
    )

    db.add(escrow)
    db.commit()
    db.refresh(escrow)

    return escrow


# ----------------------------------
# Share Report (Agent only)
# ----------------------------------
@router.post("/{escrow_id}/share-report", response_model=EscrowResponse)
async def share_report(
    escrow_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    escrow = db.get(EscrowTransaction, escrow_id)

    if not escrow:
        raise HTTPException(404, "Escrow not found")

    if current_user.id != escrow.agent_user_id:
        raise HTTPException(403, "Only assigned agent can share report")

    EscrowService.transition(escrow, EscrowStatus.REPORT_SHARED)

    db.commit()
    db.refresh(escrow)

    return escrow


# ----------------------------------
# Buyer Confirm
# ----------------------------------
@router.post("/{escrow_id}/buyer-confirm", response_model=ConfirmResponse)
async def buyer_confirm(
    escrow_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    escrow = db.get(EscrowTransaction, escrow_id)

    if not escrow:
        raise HTTPException(404, "Escrow not found")

    if current_user.id != escrow.buyer_user_id:
        raise HTTPException(403, "Only buyer can confirm")

    if escrow.is_disputed:
        raise HTTPException(400, "Escrow under dispute")

    escrow.agreement_accepted_by_buyer = True

    # Status logic
    if escrow.agreement_accepted_by_seller:
        EscrowService.transition(escrow, EscrowStatus.READY_FOR_RELEASE)
    else:
        EscrowService.transition(escrow, EscrowStatus.BUYER_CONFIRMED)

    db.commit()
    db.refresh(escrow)

    return escrow


# ----------------------------------
# Seller Confirm
# ----------------------------------
@router.post("/{escrow_id}/seller-confirm", response_model=ConfirmResponse)
async def seller_confirm(
    escrow_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    escrow = db.get(EscrowTransaction, escrow_id)

    if not escrow:
        raise HTTPException(404, "Escrow not found")

    if current_user.id != escrow.seller_user_id:
        raise HTTPException(403, "Only seller can confirm")

    if escrow.is_disputed:
        raise HTTPException(400, "Escrow under dispute")

    escrow.agreement_accepted_by_seller = True

    # Status logic
    if escrow.agreement_accepted_by_buyer:
        EscrowService.transition(escrow, EscrowStatus.READY_FOR_RELEASE)
    else:
        EscrowService.transition(escrow, EscrowStatus.SELLER_CONFIRMED)

    db.commit()
    db.refresh(escrow)

    return escrow


# ----------------------------------
# Release Funds (Admin only)
# ----------------------------------
@router.post("/{escrow_id}/release")
async def release(
    escrow_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    escrow = db.get(EscrowTransaction, escrow_id)

    if not escrow:
        raise HTTPException(404, "Escrow not found")

    if current_user.user_type != UserType.ADMIN.value:
        raise HTTPException(403, "Admin privileges required")

    if escrow.status != EscrowStatus.READY_FOR_RELEASE.value:
        raise HTTPException(400, "Escrow not ready for release")

    if escrow.is_disputed:
        raise HTTPException(400, "Escrow under dispute")

    EscrowService.transition(escrow, EscrowStatus.RELEASED)

    escrow.released_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(escrow)

    return {
        "message": "Funds released successfully",
        "status": escrow.status
    }