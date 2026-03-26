from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.database import get_db
from app.utils.security import get_current_user
from app.models.users import User

from app.services.verification_orchestrator_service import run_full_verification


router = APIRouter(
    prefix="/verification",
    tags=["Verification Pipeline"],
)


# ---------------------------------------------------
# ADMIN CHECK
# ---------------------------------------------------

async def get_current_admin(
    current_user: User = Depends(get_current_user)
):

    if current_user.user_type != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin can run verification pipeline"
        )

    return current_user


# ---------------------------------------------------
# RUN FULL VERIFICATION PIPELINE
# ---------------------------------------------------

@router.post("/run/{verification_request_id}")
async def run_full_pipeline(
    verification_request_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):

    result = await run_full_verification(
        db,
        verification_request_id,
    )

    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Verification request not found"
        )

    return {
        "message": "Verification pipeline completed successfully",
        "verification_request_id": verification_request_id,
        "results": result,
    }