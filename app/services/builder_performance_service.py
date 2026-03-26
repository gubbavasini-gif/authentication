from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func

from app.models.builder_projects import BuilderProjects
from app.models.builder_reviews import BuilderReviews
from app.models.leads import Leads
from app.models.users import User


async def builder_dashboard_performance(db: AsyncSession, builder_id):

    # ---------------------------------------------------
    # CHECK BUILDER EXISTS
    # ---------------------------------------------------

    builder_query = await db.execute(
        select(User).where(User.id == builder_id)
    )

    builder = builder_query.scalars().first()

    if not builder:
        return None


    # ---------------------------------------------------
    # PROJECT METRICS
    # ---------------------------------------------------

    projects_query = await db.execute(
        select(
            func.count(BuilderProjects.id),
            func.sum(BuilderProjects.total_units),
            func.sum(BuilderProjects.sold_units)
        ).where(
            BuilderProjects.builder_id == builder_id
        )
    )

    total_projects, total_units, sold_units = projects_query.first()

    total_projects = total_projects or 0
    total_units = total_units or 0
    sold_units = sold_units or 0


    # Ongoing projects
    ongoing_query = await db.execute(
        select(func.count()).select_from(BuilderProjects).where(
            BuilderProjects.builder_id == builder_id,
            BuilderProjects.project_status == "ONGOING"
        )
    )

    ongoing = ongoing_query.scalar() or 0


    # Completed projects
    completed_query = await db.execute(
        select(func.count()).select_from(BuilderProjects).where(
            BuilderProjects.builder_id == builder_id,
            BuilderProjects.project_status == "COMPLETED"
        )
    )

    completed = completed_query.scalar() or 0


    # ---------------------------------------------------
    # LEADS METRICS
    # ---------------------------------------------------

    # Get builder project ids
    project_ids_query = await db.execute(
        select(BuilderProjects.id).where(
            BuilderProjects.builder_id == builder_id
        )
    )

    project_ids = [row[0] for row in project_ids_query.fetchall()]


    if project_ids:

        leads_query = await db.execute(
            select(func.count()).select_from(Leads).where(
                Leads.matched_properties.overlap(project_ids)
            )
        )

        total_leads = leads_query.scalar() or 0


        converted_query = await db.execute(
            select(func.count()).select_from(Leads).where(
                Leads.matched_properties.overlap(project_ids),
                Leads.status == "CONVERTED"
            )
        )

        converted = converted_query.scalar() or 0

    else:
        total_leads = 0
        converted = 0


    conversion_rate = (
        (converted / total_leads) * 100
        if total_leads else 0
    )


    # ---------------------------------------------------
    # REVIEW METRICS
    # ---------------------------------------------------

    review_query = await db.execute(
        select(
            func.count(BuilderReviews.id),
            func.avg(BuilderReviews.overall_rating)
        ).where(
            BuilderReviews.builder_id == builder_id
        )
    )

    total_reviews, avg_rating = review_query.first()

    total_reviews = total_reviews or 0
    avg_rating = float(avg_rating or 0)


    # ---------------------------------------------------
    # FINAL RESPONSE
    # ---------------------------------------------------

    return {
        "total_projects": total_projects,
        "ongoing_projects": ongoing,
        "completed_projects": completed,
        "total_units": total_units,
        "sold_units": sold_units,
        "total_leads": total_leads,
        "converted_leads": converted,
        "conversion_rate": round(conversion_rate, 2),
        "average_rating": round(avg_rating, 2),
        "total_reviews": total_reviews
    }