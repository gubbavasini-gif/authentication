from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.users import User

from app.core.database import get_db
from app.utils.security import get_current_user

from app.schemas.agent_reviews import (
    AgentReviewCreateSchema,
    AgentReviewUpdateSchema,
    AgentReviewResponseSchema,
    AgentRatingSummarySchema
)

from app.services.agent_review_service import (
    create_agent_review,
    get_reviews_for_agent,
    get_my_written_reviews,
    calculate_agent_rating,
    update_review,
    delete_review
)

router = APIRouter(prefix="/agent-reviews", tags=["Agent Reviews"])


# --------------------------------------------------
# ROLE DEPENDENCIES
# --------------------------------------------------

async def get_current_buyer(
    current_user: User = Depends(get_current_user)
) -> User:

    if current_user.user_type != "buyer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only buyers can perform this action"
        )

    return current_user


async def get_current_admin(
    current_user: User = Depends(get_current_user)
) -> User:

    if current_user.user_type != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can perform this action"
        )

    return current_user


async def get_current_agent(
    current_user: User = Depends(get_current_user)
) -> User:

    if current_user.user_type != "agent":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only agents can perform this action"
        )

    return current_user


# --------------------------------------------------
# CREATE REVIEW (BUYER ONLY)
# --------------------------------------------------

@router.post("/", response_model=AgentReviewResponseSchema)
async def submit_review(
    data: AgentReviewCreateSchema,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_buyer)
):

    return await create_agent_review(db, data, current_user.id)


# --------------------------------------------------
# GET REVIEWS FOR AGENT (ADMIN)
# --------------------------------------------------

@router.get("/agent/{agent_id}")
async def get_agent_reviews(
    agent_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):

    return await get_reviews_for_agent(db, agent_id)


# --------------------------------------------------
# GET MY WRITTEN REVIEWS (BUYER ONLY)
# --------------------------------------------------

@router.get("/me")
async def my_reviews(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_buyer)
):

    return await get_my_written_reviews(db, current_user.id)


# --------------------------------------------------
# AGENT RATING SUMMARY (ADMIN)
# --------------------------------------------------

@router.get(
    "/agent/{agent_id}/summary",
    response_model=AgentRatingSummarySchema
)
async def agent_rating_summary(
    agent_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)
    
):

    return await calculate_agent_rating(db, agent_id)


# --------------------------------------------------
# UPDATE REVIEW (BUYER OWNER ONLY)
# --------------------------------------------------

@router.put("/{review_id}")
async def edit_review(
    review_id: str,
    data: AgentReviewUpdateSchema,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_buyer)
):

    review = await update_review(
        db,
        review_id,
        current_user.id,
        data
    )

    if not review:
        raise HTTPException(
            status_code=404,
            detail="Review not found or not owned by user"
        )

    return review


# --------------------------------------------------
# DELETE REVIEW (BUYER OWNER OR ADMIN)
# --------------------------------------------------

@router.delete("/{review_id}")
async def remove_review(
    review_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Admin can delete any review
    if current_user.user_type == "admin":
        success = await delete_review(db, review_id, None)

    # Buyer can delete their own review
    elif current_user.user_type == "buyer":
        success = await delete_review(db, review_id, current_user.id)

    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not allowed to delete reviews"
        )

    if not success:
        raise HTTPException(status_code=404, detail="Review not found")

    return {"message": "Review deleted successfully"}