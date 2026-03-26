from datetime import datetime, timezone
from decimal import Decimal
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.escrow import EscrowTransaction
from app.utils.enums import EscrowStatus


class DisputeService:

    @staticmethod
    async def raise_dispute(
        db: AsyncSession,
        escrow: EscrowTransaction,
        dispute_reason: str,
        raised_by: str
    ):
        """
        Raise dispute for an escrow transaction.
        """

        if escrow.is_disputed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Escrow already under dispute"
            )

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

        escrow.is_disputed = True
        escrow.dispute_reason = dispute_reason
        escrow.dispute_raised_by = raised_by
        escrow.dispute_raised_at = datetime.now(timezone.utc)
        escrow.status = EscrowStatus.DISPUTED.value

        await db.commit()
        await db.refresh(escrow)

        return escrow

    @staticmethod
    async def admin_resolve(
        db: AsyncSession,
        escrow: EscrowTransaction,
        action: str,
        partial_amount: Decimal | None = None
    ):
        """
        Admin resolves escrow dispute.
        """

        if not escrow.is_disputed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Escrow is not under dispute"
            )

        # ----------------------------
        # Validate Partial Settlement
        # ----------------------------
        if action == "PARTIAL":

            if partial_amount is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Partial amount required"
                )

            if partial_amount <= Decimal("0"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid partial amount"
                )

            if partial_amount > escrow.token_amount:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Partial amount exceeds escrow amount"
                )

            escrow.partial_settlement_amount = partial_amount

        escrow.dispute_resolution = action
        escrow.dispute_resolved_at = datetime.now(timezone.utc)
        escrow.is_disputed = False

        # ----------------------------
        # Resolution Logic
        # ----------------------------
        if action == "RELEASE":
            escrow.status = EscrowStatus.RELEASED.value

        elif action == "REFUND":
            escrow.status = EscrowStatus.REFUNDED.value

        elif action == "PARTIAL":
            escrow.status = EscrowStatus.RESOLVED.value

        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid resolution action"
            )

        await db.commit()
        await db.refresh(escrow)

        return escrow
