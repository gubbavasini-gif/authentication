from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from datetime import datetime

from app.models.leads import Leads
from app.models.builder_projects import BuilderProjects


# =====================================================
# HELPER - GET BUILDER PROJECT CITIES
# =====================================================

async def get_builder_project_cities(db: AsyncSession, builder_id):

    project_query = await db.execute(
        select(BuilderProjects.city).where(
            BuilderProjects.builder_id == builder_id
        )
    )

    cities = project_query.scalars().all()

    return list(set(cities))


# =====================================================
# GET LEADS FOR BUILDER
# =====================================================

async def get_leads_for_builder(db: AsyncSession, builder_id):

    try:

        cities = await get_builder_project_cities(db, builder_id)

        if not cities:
            return []

        result = await db.execute(
            select(Leads).where(
                Leads.preferred_localities.overlap(cities)
            )
        )

        return result.scalars().all()

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch leads: {str(e)}"
        )


# =====================================================
# GET SINGLE LEAD
# =====================================================

async def get_single_lead(db: AsyncSession, lead_id):

    try:

        result = await db.execute(
            select(Leads).where(Leads.id == lead_id)
        )

        lead = result.scalars().first()

        if not lead:
            raise HTTPException(
                status_code=404,
                detail="Lead not found"
            )

        return lead

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch lead: {str(e)}"
        )


# =====================================================
# UPDATE LEAD STATUS
# =====================================================

async def update_lead_status(db: AsyncSession, lead_id, status):

    try:

        result = await db.execute(
            select(Leads).where(Leads.id == lead_id)
        )

        lead = result.scalars().first()

        if not lead:
            raise HTTPException(
                status_code=404,
                detail="Lead not found"
            )

        lead.status = status
        lead.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(lead)

        return lead

    except HTTPException:
        raise

    except Exception as e:

        await db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Failed to update lead status: {str(e)}"
        )


# =====================================================
# DASHBOARD
# =====================================================

async def builder_lead_dashboard(db: AsyncSession, builder_id):

    try:

        leads = await get_leads_for_builder(db, builder_id)

        total = len(leads)

        new = len([l for l in leads if l.status == "NEW"])
        contacted = len([l for l in leads if l.status == "CONTACTED"])
        visits = len([l for l in leads if l.status == "SITE_VISIT"])
        converted = len([l for l in leads if l.status == "CONVERTED"])
        lost = len([l for l in leads if l.status == "LOST"])

        conversion_rate = (converted / total) * 100 if total else 0

        return {
            "total_leads": total,
            "new_leads": new,
            "contacted": contacted,
            "site_visits": visits,
            "converted": converted,
            "lost": lost,
            "conversion_rate": round(conversion_rate, 2)
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to build dashboard: {str(e)}"
        )


# =====================================================
# PROJECT ANALYTICS
# =====================================================

async def project_wise_lead_count(db: AsyncSession, builder_id):

    try:

        projects_query = await db.execute(
            select(BuilderProjects).where(
                BuilderProjects.builder_id == builder_id
            )
        )

        projects = projects_query.scalars().all()

        if not projects:
            return []

        data = []

        for project in projects:

            leads_query = await db.execute(
                select(Leads).where(
                    Leads.preferred_localities.overlap([project.city])
                )
            )

            count = len(leads_query.scalars().all())

            data.append({
                "project_id": project.id,
                "project_name": project.project_name,
                "lead_count": count
            })

        return data

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch project analytics: {str(e)}"
        )


# =====================================================
# UNLOCK CONTACT
# =====================================================

async def unlock_contact(db: AsyncSession, lead_id):

    try:

        result = await db.execute(
            select(Leads).where(Leads.id == lead_id)
        )

        lead = result.scalars().first()

        if not lead:
            raise HTTPException(
                status_code=404,
                detail="Lead not found"
            )

        lead.contact_unlocked = True
        lead.contact_unlocked_at = datetime.utcnow()

        await db.commit()
        await db.refresh(lead)

        return lead

    except HTTPException:
        raise

    except Exception as e:

        await db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Failed to unlock contact: {str(e)}"
        )