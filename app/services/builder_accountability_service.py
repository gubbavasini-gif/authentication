from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from datetime import datetime

from app.models.builder_reviews import BuilderReviews
from app.models.users import User


async def sync_builder_profile_metrics(db: AsyncSession, builder_id):
    """
    Sync builder metrics:
    - Average project rating
    - Total reviews
    """

    # ---------------------------------------------------
    # GET REVIEW METRICS
    # ---------------------------------------------------

    review_result = await db.execute(
        select(
            func.count(BuilderReviews.id),
            func.avg(BuilderReviews.overall_rating)
        ).where(
            BuilderReviews.builder_id == builder_id
        )
    )

    total_reviews, avg_rating = review_result.first()

    total_reviews = total_reviews or 0
    avg_rating = float(avg_rating or 0)

    # ---------------------------------------------------
    # GET BUILDER USER
    # ---------------------------------------------------

    user_result = await db.execute(
        select(User).where(
            User.id == builder_id
        )
    )

    builder = user_result.scalars().first()

    if not builder:
        return False

    # ---------------------------------------------------
    # UPDATE BUILDER METRICS
    # ---------------------------------------------------

    builder.average_project_rating = round(avg_rating, 2)
    builder.total_reviews = total_reviews
    builder.updated_at = datetime.utcnow()

    await db.commit()

    return True