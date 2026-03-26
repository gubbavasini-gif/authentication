from fastapi import HTTPException
from app.models.verification_requests import VerificationRequests


async def validate_module_requested(
    db,
    verification_request_id,
    module_name: str,
):

    request = await db.get(
        VerificationRequests,
        verification_request_id,
    )

    if not request:
        raise HTTPException(
            status_code=404,
            detail="Verification request not found",
        )

    selected_modules = request.modules_requested or []

    if module_name not in selected_modules:
        raise HTTPException(
            status_code=400,
            detail=f"{module_name.upper()} verification not requested",
        )