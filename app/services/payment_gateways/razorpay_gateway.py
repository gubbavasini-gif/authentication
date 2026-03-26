import hmac
import hashlib
import razorpay
import asyncio
from decimal import Decimal
from fastapi import HTTPException
from app.core.config import settings


class RazorpayGateway:

    def __init__(self):
        if not settings.RAZORPAY_KEY or not settings.RAZORPAY_SECRET:
            raise HTTPException(
                status_code=500,
                detail="Razorpay credentials not configured"
            )

        self.client = razorpay.Client(
            auth=(settings.RAZORPAY_KEY, settings.RAZORPAY_SECRET)
        )

    # ----------------------------------
    # Create Order (Async Safe)
    # ----------------------------------
    async def create_order(self, escrow):
        """
        Creates Razorpay order safely inside async FastAPI.
        """

        if escrow.token_amount <= Decimal("0"):
            raise HTTPException(
                status_code=400,
                detail="Invalid token amount"
            )

        amount_paisa = int(escrow.token_amount * Decimal("100"))

        try:
            order = await asyncio.to_thread(
                self.client.order.create,
                {
                    "amount": amount_paisa,
                    "currency": "INR",
                    "receipt": str(escrow.id)
                }
            )
            return order

        except Exception:
            raise HTTPException(
                status_code=502,
                detail="Failed to create Razorpay order"
            )

    # ----------------------------------
    # Verify Webhook Signature
    # ----------------------------------
    def verify_signature(self, body: bytes, signature: str):

        webhook_secret = settings.RAZORPAY_WEBHOOK_SECRET

        if not webhook_secret:
            raise HTTPException(
                status_code=500,
                detail="Webhook secret not configured"
            )

        generated_signature = hmac.new(
            webhook_secret.encode(),
            body,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(generated_signature, signature):
            raise HTTPException(
                status_code=400,
                detail="Invalid Razorpay webhook signature"
            )

    # ----------------------------------
    # Validate Event
    # ----------------------------------
    def validate_event(self, payload: dict):

        if payload.get("event") != "payment.captured":
            raise HTTPException(
                status_code=400,
                detail="Unsupported webhook event"
            )

    # ----------------------------------
    # Extract Order ID
    # ----------------------------------
    def extract_order_id(self, payload: dict) -> str:
        try:
            return payload["payload"]["payment"]["entity"]["order_id"]
        except KeyError:
            raise HTTPException(
                status_code=400,
                detail="Invalid webhook payload: order_id missing"
            )

    # ----------------------------------
    # Extract Payment ID
    # ----------------------------------
    def extract_payment_id(self, payload: dict) -> str:
        try:
            return payload["payload"]["payment"]["entity"]["id"]
        except KeyError:
            raise HTTPException(
                status_code=400,
                detail="Invalid webhook payload: payment_id missing"
            )

    # ----------------------------------
    # Extract Amount
    # ----------------------------------
    def extract_amount(self, payload: dict) -> int:
        try:
            return int(payload["payload"]["payment"]["entity"]["amount"])
        except (KeyError, TypeError, ValueError):
            raise HTTPException(
                status_code=400,
                detail="Invalid webhook payload: amount missing or invalid"
            )