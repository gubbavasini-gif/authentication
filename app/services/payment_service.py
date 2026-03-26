from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.payments import Payments
from app.models.escrow import EscrowTransaction
from app.models.users import User
from app.utils.enums import EscrowStatus, PaymentStatus
from app.services.payment_gateways.razorpay_gateway import RazorpayGateway


class PaymentService:

    @staticmethod
    async def create_order(
        db: Session,
        escrow: EscrowTransaction,
        current_user: User
    ):
        """
        Creates Razorpay order and stores payment record.
        Only escrow buyer can create payment order.
        """

        # 🔒 Authorization check
        if escrow.buyer_user_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="Only buyer can create payment order"
            )

        # 1️⃣ Validate escrow state
        if escrow.is_disputed:
            raise HTTPException(400, "Escrow is under dispute")

        if escrow.status != EscrowStatus.CREATED.value:
            raise HTTPException(400, "Invalid escrow state")

        # 2️⃣ Prevent duplicate payment
        result = db.execute(
            select(Payment).where(
                Payment.reference_id == escrow.id,
                Payment.reference_type == "ESCROW"
            )
        )

        existing_payment = result.scalar_one_or_none()

        if existing_payment:
            raise HTTPException(400, "Payment order already exists")

        # 3️⃣ Create Razorpay order
        gateway = RazorpayGateway()
        order = await gateway.create_order(escrow)

        # 4️⃣ Move escrow to PAYMENT_PENDING
        escrow.status = EscrowStatus.PAYMENT_PENDING.value

        # 5️⃣ Create Payment record
        payment = Payment(
            user_id=current_user.id,
            payment_type="ESCROW_DEPOSIT",
            amount=escrow.token_amount,
            payment_gateway="RAZORPAY",
            gateway_order_id=order["id"],
            status=PaymentStatus.ORDER_CREATED.value,
            reference_id=escrow.id,
            reference_type="ESCROW",
            property_id=escrow.property_id
        )

        db.add(payment)

        db.commit()
        db.refresh(payment)

        return order