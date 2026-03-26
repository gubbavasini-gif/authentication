from fastapi import HTTPException
from app.services.payment_gateways.razorpay_gateway import RazorpayGateway


SUPPORTED_GATEWAYS = {
    "razorpay": RazorpayGateway,
}


async def get_gateway(provider: str):
    """
    Returns payment gateway instance based on provider.
    """

    if not provider:
        raise HTTPException(
            status_code=400,
            detail="Payment provider is required"
        )

    provider = provider.lower()

    gateway_class = SUPPORTED_GATEWAYS.get(provider)

    if not gateway_class:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported payment provider: {provider}"
        )

    return gateway_class()