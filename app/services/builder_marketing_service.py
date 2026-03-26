import uuid
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.payments import Payments
from app.models.builder_projects import BuilderProjects
from app.models.leads import Leads


# =====================================================
# CREATE PROMOTION PAYMENT
# =====================================================

async def promote_project_service(
    db: AsyncSession,
    project_id,
    user_id
):

    project = await db.get(BuilderProjects, project_id)

    if not project:
        return None

    payment = Payments(
        id=uuid.uuid4(),
        user_id=user_id,
        payment_type="PROJECT_PROMOTION",
        amount=999.00,
        currency="INR",
        status="PENDING",
        reference_id=project_id,
        reference_type="PROJECT",
        initiated_at=datetime.utcnow(),
        created_at=datetime.utcnow()
    )

    db.add(payment)
    await db.commit()
    await db.refresh(payment)

    return payment


# =====================================================
# GET BUILDER PROMOTIONS
# =====================================================

async def get_builder_promotions_service(db: AsyncSession, user_id):

    result = await db.execute(
        select(Payments).where(
            Payments.user_id == user_id,
            Payments.payment_type == "PROJECT_PROMOTION",
            Payments.status == "SUCCESS"
        )
    )

    payments = result.scalars().all()

    response = []

    for payment in payments:
        project = await db.get(BuilderProjects, payment.reference_id)

        if project:
            response.append({
                "project_id": project.id,
                "project_name": project.project_name,
                "promoted_at": payment.completed_at
            })

    return response


# =====================================================
# FEATURED PROJECTS
# =====================================================

async def featured_projects_service(db: AsyncSession):

    result = await db.execute(
        select(Payments).where(
            Payments.payment_type == "PROJECT_PROMOTION",
            Payments.status == "SUCCESS"
        )
    )

    payments = result.scalars().all()

    featured = []

    for payment in payments:
        project = await db.get(BuilderProjects, payment.reference_id)
        if project:
            featured.append(project)

    return featured


# =====================================================
# MARKETING PERFORMANCE
# =====================================================

async def marketing_performance_service(db: AsyncSession, project_id):

    result = await db.execute(select(Leads))
    leads = result.scalars().all()

    total = 0
    converted = 0

    for lead in leads:
        if lead.matched_properties and project_id in lead.matched_properties:
            total += 1

            if lead.awarded_to_agent_id:
                converted += 1

    rate = (converted / total * 100) if total else 0

    return {
        "project_id": project_id,
        "total_leads": total,
        "converted_leads": converted,
        "conversion_rate": round(rate, 2)
    }


# =====================================================
# MARKETING ROI
# =====================================================

async def marketing_roi_service(db: AsyncSession, project_id):

    result = await db.execute(
        select(Payments).where(
            Payments.reference_id == project_id,
            Payments.payment_type == "PROJECT_PROMOTION",
            Payments.status == "SUCCESS"
        )
    )

    payments = result.scalars().all()

    spend = sum(float(p.amount or 0) for p in payments)

    perf = await marketing_performance_service(db, project_id)

    conversions = perf["converted_leads"]

    roi = conversions / spend if spend else 0

    return {
        "project_id": project_id,
        "promotion_spend": spend,
        "conversions": conversions,
        "roi_score": round(roi, 4)
    }
