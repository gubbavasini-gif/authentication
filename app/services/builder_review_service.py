from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from datetime import datetime

from app.models.builder_reviews import BuilderReviews
from app.models.builder_projects import BuilderProjects
from app.models.users import User

from app.schemas.builder_reviews import BuilderReviewCreateSchema
from app.services.builder_accountability_service import sync_builder_profile_metrics


# =====================================================
# CREATE REVIEW
# =====================================================

async def create_builder_review(
    db: AsyncSession,
    data: BuilderReviewCreateSchema,
    reviewer_id
):

    try:

        # --------------------------------------------------
        # CHECK BUILDER USER EXISTS
        # --------------------------------------------------

        builder_result = await db.execute(
            select(User).where(User.id == data.builder_id)
        )

        builder = builder_result.scalars().first()

        if not builder:
            raise HTTPException(
                status_code=404,
                detail="Builder not found"
            )

        # Optional: ensure user role is builder
        

        # --------------------------------------------------
        # CHECK PROJECT EXISTS
        # --------------------------------------------------

        project_result = await db.execute(
            select(BuilderProjects).where(
                BuilderProjects.id == data.project_id
            )
        )

        project = project_result.scalars().first()

        if not project:
            raise HTTPException(
                status_code=404,
                detail="Project not found"
            )


        # --------------------------------------------------
        # VALIDATE PROJECT BELONGS TO BUILDER
        # --------------------------------------------------

        if project.builder_id != data.builder_id:
            raise HTTPException(
                status_code=400,
                detail="Project does not belong to this builder"
            )


        # --------------------------------------------------
        # PREVENT DUPLICATE REVIEW
        # --------------------------------------------------

        duplicate_query = await db.execute(
            select(BuilderReviews).where(
                BuilderReviews.builder_id == data.builder_id,
                BuilderReviews.project_id == data.project_id,
                BuilderReviews.reviewer_user_id == reviewer_id
            )
        )

        existing_review = duplicate_query.scalars().first()

        if existing_review:
            raise HTTPException(
                status_code=400,
                detail="You already submitted a review for this builder and project"
            )


        # --------------------------------------------------
        # CALCULATE OVERALL RATING
        # --------------------------------------------------

        overall_rating = round(
            (
                data.construction_quality_rating +
                data.timely_delivery_rating +
                data.customer_service_rating +
                data.value_for_money_rating +
                data.amenities_rating
            ) / 5,
            2
        )


        # --------------------------------------------------
        # CREATE REVIEW
        # --------------------------------------------------

        review = BuilderReviews(

            builder_id=data.builder_id,
            project_id=data.project_id,
            reviewer_user_id=reviewer_id,

            overall_rating=overall_rating,

            construction_quality_rating=data.construction_quality_rating,
            timely_delivery_rating=data.timely_delivery_rating,
            customer_service_rating=data.customer_service_rating,
            value_for_money_rating=data.value_for_money_rating,
            amenities_rating=data.amenities_rating,

            review_title=data.review_title,
            review_text=data.review_text,

            pros=data.pros,
            cons=data.cons,

            unit_type=data.unit_type,
            purchase_date=data.purchase_date,
            possession_date=data.possession_date,

            was_delayed=data.was_delayed,
            delay_months=data.delay_months,

            is_verified_buyer=data.is_verified_buyer,

            photo_urls=data.photo_urls,
            video_url=data.video_url,

            is_published=True,
            is_flagged=False,
            moderation_status="APPROVED",

            created_at=datetime.utcnow()
        )

        db.add(review)

        await db.commit()
        await db.refresh(review)

        await sync_builder_profile_metrics(db, data.builder_id)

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
# GET REVIEWS FOR BUILDER
# =====================================================

async def get_reviews_for_builder(db: AsyncSession, builder_id):

    try:

        result = await db.execute(
            select(BuilderReviews).where(
                BuilderReviews.builder_id == builder_id
            )
        )

        return result.scalars().all()

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch reviews: {str(e)}"
        )


# =====================================================
# BUILDER RATING SUMMARY
# =====================================================

async def calculate_builder_rating_summary(db: AsyncSession, builder_id):

    result = await db.execute(
        select(BuilderReviews).where(
            BuilderReviews.builder_id == builder_id
        )
    )

    reviews = result.scalars().all()

    total = len(reviews)

    if total == 0:
        return {
            "builder_id": builder_id,
            "average_overall_rating": 0,
            "average_construction_quality": 0,
            "average_timely_delivery": 0,
            "average_customer_service": 0,
            "average_value_for_money": 0,
            "average_amenities": 0,
            "total_reviews": 0
        }

    return {
        "builder_id": builder_id,
        "average_overall_rating": round(sum(r.overall_rating for r in reviews)/total, 2),
        "average_construction_quality": round(sum(r.construction_quality_rating for r in reviews)/total, 2),
        "average_timely_delivery": round(sum(r.timely_delivery_rating for r in reviews)/total, 2),
        "average_customer_service": round(sum(r.customer_service_rating for r in reviews)/total, 2),
        "average_value_for_money": round(sum(r.value_for_money_rating for r in reviews)/total, 2),
        "average_amenities": round(sum(r.amenities_rating for r in reviews)/total, 2),
        "total_reviews": total
    }


# =====================================================
# UPDATE REVIEW
# =====================================================

async def update_builder_review(db: AsyncSession, review_id, reviewer_id, data):

    try:

        result = await db.execute(
            select(BuilderReviews).where(
                BuilderReviews.id == review_id,
                BuilderReviews.reviewer_user_id == reviewer_id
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

        await sync_builder_profile_metrics(db, review.builder_id)

        return review

    except HTTPException:
        raise

    except Exception as e:

        await db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Failed to update review: {str(e)}"
        )