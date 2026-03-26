from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from datetime import datetime

from app.services.agent_accountability_service import sync_agent_profile_metrics

from app.models.agent_reviews import AgentReviews
from app.models.listing import PropertyListing
from app.models.users import User

from app.schemas.agent_reviews import AgentReviewCreateSchema, AgentReviewUpdateSchema


# =====================================================
# CREATE REVIEW
# =====================================================


async def create_agent_review(
    db: AsyncSession,
    data: AgentReviewCreateSchema,
    reviewer_id
):

    try:

        # --------------------------------------------------
        # CHECK PROPERTY EXISTS
        # --------------------------------------------------

        property_result = await db.execute(
            select(PropertyListing).where(PropertyListing.id == data.property_id)
        )
        property_obj = property_result.scalars().first()

        if not property_obj:
            raise HTTPException(
                status_code=404,
                detail="Property not found"
            )


        # --------------------------------------------------
        # CHECK AGENT EXISTS
        # --------------------------------------------------

        agent_result = await db.execute(
            select(User).where(
                User.id == data.agent_id
            )
        )

        agent = agent_result.scalars().first()

        if not agent:
            raise HTTPException(
                status_code=404,
                detail="Agent not found"
            )


        # --------------------------------------------------
        # PREVENT DUPLICATE REVIEW
        # --------------------------------------------------

        duplicate_query = await db.execute(
            select(AgentReviews).where(
                AgentReviews.agent_id == data.agent_id,
                AgentReviews.property_id == data.property_id,
                AgentReviews.reviewer_user_id == reviewer_id
            )
        )

        existing_review = duplicate_query.scalars().first()

        if existing_review:
            raise HTTPException(
                status_code=400,
                detail="You have already submitted a review for this property and agent"
            )


        # --------------------------------------------------
        # CALCULATE OVERALL RATING
        # --------------------------------------------------

        overall_rating = round(
            (
                data.professionalism_rating +
                data.response_time_rating +
                data.transparency_rating +
                data.market_knowledge_rating +
                data.negotiation_skills_rating
            ) / 5,
            2
        )


        review = AgentReviews(
            agent_id=data.agent_id,
            reviewer_user_id=reviewer_id,
            property_id=data.property_id,

            overall_rating=overall_rating,

            professionalism_rating=data.professionalism_rating,
            response_time_rating=data.response_time_rating,
            transparency_rating=data.transparency_rating,
            market_knowledge_rating=data.market_knowledge_rating,
            negotiation_skills_rating=data.negotiation_skills_rating,

            review_title=data.review_title,
            review_text=data.review_text,

            pros=data.pros,
            cons=data.cons,

            transaction_type=data.transaction_type,
            deal_closed=data.deal_closed,

            deal_value=data.deal_value,

            is_verified_buyer=data.is_verified_buyer,

            is_published=True,
            is_flagged=False,
            moderation_status="APPROVED",

            created_at=datetime.utcnow()
        )

        db.add(review)
        await db.commit()
        await db.refresh(review)

        await sync_agent_profile_metrics(db, data.agent_id)

        return review

    except HTTPException:
        raise

    except Exception as e:

        await db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Failed to create review: {str(e)}"
        )

# =====================================================
# GET REVIEWS FOR AGENT
# =====================================================

async def get_reviews_for_agent(db: AsyncSession, agent_id):

    try:

        result = await db.execute(
            select(AgentReviews).where(AgentReviews.agent_id == agent_id)
        )

        return result.scalars().all()

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch reviews: {str(e)}"
        )


# =====================================================
# GET MY REVIEWS
# =====================================================

async def get_my_written_reviews(db: AsyncSession, user_id):

    try:

        result = await db.execute(
            select(AgentReviews).where(
                AgentReviews.reviewer_user_id == user_id
            )
        )

        return result.scalars().all()

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch user reviews: {str(e)}"
        )


# =====================================================
# CALCULATE AGENT RATING
# =====================================================

async def calculate_agent_rating(db: AsyncSession, agent_id):

    try:

        result = await db.execute(
            select(AgentReviews).where(
                AgentReviews.agent_id == agent_id
            )
        )

        reviews = result.scalars().all()

        total = len(reviews)

        if total == 0:
            return {
                "agent_id": agent_id,
                "average_overall_rating": 0,
                "average_professionalism": 0,
                "average_response_time": 0,
                "average_transparency": 0,
                "average_market_knowledge": 0,
                "average_negotiation_skills": 0,
                "total_reviews": 0
            }

        summary = {
            "agent_id": agent_id,
            "average_overall_rating": round(
                sum(float(r.overall_rating) for r in reviews) / total, 2
            ),
            "average_professionalism": round(
                sum(r.professionalism_rating for r in reviews) / total, 2
            ),
            "average_response_time": round(
                sum(r.response_time_rating for r in reviews) / total, 2
            ),
            "average_transparency": round(
                sum(r.transparency_rating for r in reviews) / total, 2
            ),
            "average_market_knowledge": round(
                sum(r.market_knowledge_rating for r in reviews) / total, 2
            ),
            "average_negotiation_skills": round(
                sum(r.negotiation_skills_rating for r in reviews) / total, 2
            ),
            "total_reviews": total
        }

        return summary

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Failed to calculate rating: {str(e)}"
        )


# =====================================================
# UPDATE REVIEW
# =====================================================

async def update_review(
    db: AsyncSession,
    review_id,
    data: AgentReviewUpdateSchema
):

    try:

        result = await db.execute(
            select(AgentReviews).where(
                AgentReviews.id == review_id
            )
        )

        review = result.scalars().first()

        if not review:
            raise HTTPException(
                status_code=404,
                detail="Review not found"
            )

        update_data = data.model_dump(exclude_unset=True)

        for key, value in update_data.items():
            setattr(review, key, value)

        review.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(review)

        await sync_agent_profile_metrics(db, review.agent_id)

        return review

    except HTTPException:
        raise

    except Exception as e:

        await db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Failed to update review: {str(e)}"
        )


# =====================================================
# DELETE REVIEW
# =====================================================

async def delete_review(db: AsyncSession, review_id):

    try:

        result = await db.execute(
            select(AgentReviews).where(
                AgentReviews.id == review_id
            )
        )

        review = result.scalars().first()

        if not review:
            raise HTTPException(
                status_code=404,
                detail="Review not found"
            )

        agent_id = review.agent_id

        await db.delete(review)
        await db.commit()

        await sync_agent_profile_metrics(db, agent_id)

        return {"message": "Review deleted successfully"}

    except HTTPException:
        raise

    except Exception as e:

        await db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete review: {str(e)}"
        )