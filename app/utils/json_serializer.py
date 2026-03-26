from decimal import Decimal
from uuid import UUID
from datetime import datetime


def json_safe(value):
    """
    Recursively convert non-JSON serializable
    objects into safe types.
    """

    if isinstance(value, dict):
        return {k: json_safe(v) for k, v in value.items()}

    if isinstance(value, list):
        return [json_safe(v) for v in value]

    if isinstance(value, Decimal):
        return float(value)

    if isinstance(value, UUID):
        return str(value)

    if isinstance(value, datetime):
        return value.isoformat()

    return value