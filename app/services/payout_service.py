from datetime import datetime, timezone
from decimal import Decimal
from fastapi import HTTPException

from app.models.escrow import EscrowTransaction
from app.utils.enums import EscrowStatus
from app.services.escrow_service import EscrowService


class PayoutService:

    # --------------------------------
    # Release escrow
    # --------------------------------
    @staticmethod
    async def release(escrow: EscrowTransaction):
        """
        Release escrow after both confirmations.
        """

        if escrow.is_disputed:
            raise HTTPException(400, "Escrow is under dispute")

        await EscrowService.transition(
            escrow,
            EscrowStatus.RELEASED
        )

        escrow.released_at = datetime.now(timezone.utc)

        return escrow


    # --------------------------------
    # Buyer backs out
    # --------------------------------
    @staticmethod
    async def buyer_forfeit(escrow: EscrowTransaction):
        """
        Buyer backs out → token forfeited.
        """

        if escrow.is_disputed:
            raise HTTPException(400, "Escrow is under dispute")

        if escrow.status in [
            EscrowStatus.RELEASED.value,
            EscrowStatus.REFUNDED.value,
            EscrowStatus.FORFEITED.value
        ]:
            raise HTTPException(400, "Invalid state transition")

        await EscrowService.transition(
            escrow,
            EscrowStatus.FORFEITED
        )

        escrow.forfeited_at = datetime.now(timezone.utc)

        return escrow


    # --------------------------------
    # Seller backs out
    # --------------------------------
    @staticmethod
    async def seller_backout(escrow: EscrowTransaction):
        """
        Seller backs out → refund.
        """

        if escrow.is_disputed:
            raise HTTPException(400, "Escrow is under dispute")

        if escrow.status in [
            EscrowStatus.RELEASED.value,
            EscrowStatus.REFUNDED.value,
            EscrowStatus.FORFEITED.value
        ]:
            raise HTTPException(400, "Invalid state transition")

        await EscrowService.transition(
            escrow,
            EscrowStatus.REFUNDED
        )

        escrow.refunded_at = datetime.now(timezone.utc)

        return escrow


    # --------------------------------
    # Partial settlement
    # --------------------------------
    @staticmethod
    async def partial_settlement(
        escrow: EscrowTransaction,
        amount: Decimal
    ):
        """
        Admin partial settlement after dispute.
        """

        if not escrow.is_disputed:
            raise HTTPException(400, "Escrow is not under dispute")

        if amount <= Decimal("0"):
            raise HTTPException(400, "Invalid partial amount")

        if amount > escrow.token_amount:
            raise HTTPException(400, "Partial amount exceeds escrow amount")

        await EscrowService.transition(
            escrow,
            EscrowStatus.RESOLVED
        )

        escrow.dispute_resolution = "PARTIAL"
        escrow.is_disputed = False
        escrow.dispute_resolved_at = datetime.now(timezone.utc)

        return escrow