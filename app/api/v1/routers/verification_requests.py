from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.database import get_db
from app.utils.security import get_current_user
from app.models.users import User

from app.schemas.verification_requests import (
    VerificationRequestCreateSchema,
    VerificationRequestResponseSchema,
)

from app.services.verification_request_service import (
    create_verification_request,
    get_verification_request,
    get_user_requests,
)

router = APIRouter(
    prefix="/verification-requests",
    tags=["Verification Requests"],
)


# ---------------------------------------------------
# ROLE CHECKS
# ---------------------------------------------------

async def get_current_buyer(
    current_user: User = Depends(get_current_user)
):
    if current_user.user_type != "buyer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only buyers can access this resource"
        )
    return current_user


async def get_current_admin(
    current_user: User = Depends(get_current_user)
):
    if current_user.user_type != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can access this resource"
        )
    return current_user


# =====================================================
# CREATE REQUEST (BUYER ONLY)
# =====================================================

@router.post("/", response_model=VerificationRequestResponseSchema)
async def create_request(
    data: VerificationRequestCreateSchema,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_buyer),
):

    request = await create_verification_request(
        db,
        current_user.id,
        data,
    )

    return request


# =====================================================
# GET MY REQUESTS (BUYER ONLY)
# =====================================================

@router.get("/me", response_model=list[VerificationRequestResponseSchema])
async def my_requests(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_buyer),
):

    return await get_user_requests(db, current_user.id)


# =====================================================
# GET SINGLE REQUEST (ADMIN)
# =====================================================

@router.get("/{request_id}", response_model=VerificationRequestResponseSchema)
async def get_request(
    request_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):

    request = await get_verification_request(db, request_id)

    if not request:
        raise HTTPException(status_code=404, detail="Verification request not found")

    return request