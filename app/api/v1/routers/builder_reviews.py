from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.database import get_db
from app.utils.security import get_current_user
from app.models.users import User

from app.services.builder_review_service import (
    create_builder_review,
    calculate_builder_rating_summary,
    update_builder_review,
    get_reviews_for_builder
)

from app.schemas.builder_reviews import (
    BuilderReviewCreateSchema,
    BuilderReviewResponseSchema
)

router = APIRouter(prefix="/builder-reviews", tags=["Builder Reviews"])


# -------------------------------
# ROLE DEPENDENCIES
# -------------------------------

async def get_current_buyer(
    current_user: User = Depends(get_current_user)
):
    if current_user.user_type != "buyer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only buyers can perform this action"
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


# -------------------------------
# CREATE REVIEW (BUYER ONLY)
# -------------------------------

@router.post("/", response_model=BuilderReviewResponseSchema)
async def create_review(
    data: BuilderReviewCreateSchema,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_buyer)
):
    return await create_builder_review(db, data, current_user.id)


# -------------------------------
# GET BUILDER REVIEWS (ADMIN ONLY)
# -------------------------------

@router.get("/{builder_id}", response_model=list[BuilderReviewResponseSchema])
async def get_builder_reviews(
    builder_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    return await get_reviews_for_builder(db, builder_id)


# -------------------------------
# RATING SUMMARY (ADMIN ONLY)
# -------------------------------

@router.get("/{builder_id}/summary")
async def rating_summary(
    builder_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    return await calculate_builder_rating_summary(db, builder_id)


# -------------------------------
# UPDATE REVIEW (BUYER ONLY)
# -------------------------------

@router.put("/{review_id}")
async def update_review(
    review_id: UUID,
    data: BuilderReviewCreateSchema,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_buyer)
):
    return await update_builder_review(
        db,
        review_id,
        current_user.id,
        data
    )