from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from sqlalchemy import select
from uuid import UUID
from decimal import Decimal
import json

from app.core.database import get_db
from app.models.escrow import EscrowTransaction
from app.models.payments import Payments
from app.schemas.payment import CreateOrderResponse

from app.services.payment_service import PaymentService
from app.services.payment_gateways.razorpay_gateway import RazorpayGateway
from app.services.webhook_service import WebhookService

from app.utils.enums import EscrowStatus, PaymentStatus
from app.utils.security import get_current_user
from app.models.users import User

router = APIRouter(prefix="/payments", tags=["Payments"])


# ====================================
# CREATE RAZORPAY ORDER
# ====================================
@router.post("/{escrow_id}/create-order", response_model=CreateOrderResponse)
async def create_order(
    escrow_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    result = db.execute(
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

    order = await PaymentService.create_order(
        db=db,
        escrow=escrow,
        current_user=current_user
    )

    return CreateOrderResponse(
        order_id=order["id"],
        amount=Decimal(order["amount"]) / Decimal("100"),
        currency=order["currency"]
    )


# ====================================
# RAZORPAY WEBHOOK
# ====================================
@router.post("/webhook/razorpay")
async def razorpay_webhook(
    request: Request,
    db: Session = Depends(get_db)
):

    gateway = RazorpayGateway()

    body = await request.body()

    signature = request.headers.get("X-Razorpay-Signature")

    if not signature:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing Razorpay signature"
        )

    try:
        gateway.verify_signature(body, signature)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid webhook signature"
        )

    try:
        payload = json.loads(body.decode())
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON payload"
        )

    event = payload.get("event")

    if event != "payment.captured":
        return {"message": f"Ignored event {event}"}

    order_id = gateway.extract_order_id(payload)
    payment_id = gateway.extract_payment_id(payload)
    amount = gateway.extract_amount(payload)

    if not order_id or not payment_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid payment payload"
        )

    # Lock payment row
    result = db.execute(
        select(Payment)
        .where(Payment.gateway_order_id == order_id)
        .with_for_update()
    )

    payment = result.scalar_one_or_none()

    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found"
        )

    if payment.status == PaymentStatus.PAID.value:
        return {"message": "Payment already processed"}

    # Lock escrow row
    escrow = db.get(EscrowTransaction, payment.reference_id)

    if not escrow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Escrow not found"
        )

    expected_amount = int(escrow.token_amount * Decimal("100"))

    if amount != expected_amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Payment amount mismatch"
        )

    await WebhookService.confirm_payment(
        db=db,
        escrow=escrow,
        payment=payment,
        payment_id=payment_id,
        amount=amount
    )

    return {
        "message": "Payment confirmed",
        "escrow_status": escrow.status
    }