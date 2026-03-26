from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.database import get_db
from app.utils.security import get_current_user
from app.models.users import User

from app.services.builder_leads_service import (
    get_leads_for_builder,
    get_single_lead,
    update_lead_status,
    builder_lead_dashboard,
    project_wise_lead_count,
    unlock_contact
)

from app.schemas.builder_leads import (
    BuilderLeadResponseSchema,
    BuilderLeadStatusUpdateSchema,
    BuilderLeadDashboardSchema
)

router = APIRouter(
    prefix="/builder-leads",
    tags=["Builder Lead Management"]
)


# ---------------------------------------------------
# BUILDER ROLE CHECK
# ---------------------------------------------------

async def get_current_builder(
    current_user: User = Depends(get_current_user)
):

    if current_user.user_type != "builder":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only builders can access this resource"
        )

    return current_user


# =====================================================
# VIEW BUILDER LEADS
# =====================================================

@router.get("/", response_model=list[BuilderLeadResponseSchema])
async def view_builder_leads(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_builder)
):

    return await get_leads_for_builder(db, current_user.id)


# =====================================================
# DASHBOARD
# =====================================================

@router.get("/dashboard", response_model=BuilderLeadDashboardSchema)
async def lead_dashboard(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_builder)
):

    return await builder_lead_dashboard(db, current_user.id)


# =====================================================
# PROJECT ANALYTICS
# =====================================================

@router.get("/project-analytics")
async def project_analytics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_builder)
):

    return await project_wise_lead_count(db, current_user.id)


# =====================================================
# GET SINGLE LEAD
# =====================================================

@router.get("/{lead_id}", response_model=BuilderLeadResponseSchema)
async def get_lead(
    lead_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_builder)
):

    return await get_single_lead(db, lead_id)


# =====================================================
# UPDATE LEAD STATUS
# =====================================================

@router.patch("/{lead_id}/status")
async def change_lead_status(
    lead_id: UUID,
    data: BuilderLeadStatusUpdateSchema,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_builder)
):

    await update_lead_status(db, lead_id, data.status)

    return {"message": "Lead status updated successfully"}


# =====================================================
# UNLOCK CONTACT
# =====================================================

@router.patch("/{lead_id}/unlock")
async def unlock_lead_contact(
    lead_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_builder)
):

    await unlock_contact(db, lead_id)

    return {"message": "Contact unlocked successfully"}