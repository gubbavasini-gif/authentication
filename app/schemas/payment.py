from pydantic import BaseModel
from decimal import Decimal


# ---------- CREATE ORDER RESPONSE ----------

class CreateOrderResponse(BaseModel):
    order_id: str
    amount: Decimal
    currency: str
