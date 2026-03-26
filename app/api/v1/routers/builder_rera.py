from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.utils.security import get_current_user
from app.models.users import User

from app.services.builder_rera_service import (
    get_rera_status,
    expiring_rera
)

# ---- NEW IMPORTS FOR KYC DOCUMENT STORAGE ----
from app.services.kyc_service import (
    create_or_get_kyc,
    upload_and_process_document
)

from app.schemas.builder_rera import BuilderReraSchema, BuilderReraStatusSchema


router = APIRouter(prefix="/builders/rera", tags=["Builder RERA Compliance"])


# --------------------------------------------------
# BUILDER ROLE CHECK
# --------------------------------------------------

async def get_current_builder(
    current_user: User = Depends(get_current_user)
):

    if current_user.user_type != "builder":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only builders can access this resource"
        )

    return current_user


# --------------------------------------------------
# GET RERA STATUS
# --------------------------------------------------

@router.get("/status")
async def rera_status(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_builder)
):

    builder = await get_rera_status(db, current_user.id)

    if not builder:
        raise HTTPException(
            status_code=404,
            detail="Builder profile not found"
        )

    return builder


# --------------------------------------------------
# CHECK RERA EXPIRY
# --------------------------------------------------

@router.get("/expiring-soon")
async def rera_expiring(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_builder)
):

    data = await expiring_rera(db, current_user.id)

    if not data:
        return {"message": "RERA expiry date not available"}

    remaining_days = data["remaining_days"]

    if remaining_days < 0:
        message = f"RERA expired {-remaining_days} days ago"

    elif remaining_days == 0:
        message = "RERA expires today"

    else:
        message = f"RERA expires in {remaining_days} days"

    return {
        "expiry_date": data["expiry_date"],
        "remaining_days": remaining_days,
        "status": message
    }