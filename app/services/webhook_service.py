from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.payments import Payments
from app.models.escrow import EscrowTransaction
from app.utils.enums import EscrowStatus, PaymentStatus


class WebhookService:

    @staticmethod
    async def confirm_payment(
        db: AsyncSession,
        escrow: EscrowTransaction,
        payment: Payments,
        payment_id: str,
        amount: int
    ):
        """
        Confirms Razorpay payment and updates escrow state.
        Webhook authentication handled via Razorpay signature.
        """

        # -------------------------
        # 1️⃣ Idempotency protection
        # -------------------------
        if payment.status == PaymentStatus.PAID.value:
            return escrow

        # -------------------------
        # 2️⃣ Escrow state validation
        # -------------------------
        if escrow.status != EscrowStatus.PAYMENT_PENDING.value:
            raise HTTPException(
                status_code=400,
                detail="Invalid escrow state for payment confirmation"
            )

        # -------------------------
        # 3️⃣ Reference validation
        # -------------------------
        if payment.reference_id != escrow.id:
            raise HTTPException(
                status_code=400,
                detail="Payment reference mismatch"
            )

        # -------------------------
        # 4️⃣ Validate amount
        # -------------------------
        expected_amount = int(
            (escrow.token_amount * Decimal("100")).quantize(Decimal("1"))
        )

        if amount != expected_amount:
            raise HTTPException(
                status_code=400,
                detail="Amount mismatch"
            )

        # -------------------------
        # 5️⃣ Update payment record
        # -------------------------
        payment.gateway_transaction_id = payment_id
        payment.status = PaymentStatus.PAID.value

        # -------------------------
        # 6️⃣ Move escrow to DEPOSITED
        # -------------------------
        escrow.status = EscrowStatus.DEPOSITED.value

        await db.commit()

        await db.refresh(escrow)

        return escrow