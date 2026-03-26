from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.database import get_db
from app.utils.security import get_current_user
from app.models.users import User

from app.services.builder_marketing_service import (
    promote_project_service,
    get_builder_promotions_service,
    featured_projects_service,
    marketing_performance_service,
    marketing_roi_service
)

from app.services.commission_service import complete_payment

from app.schemas.builder_marketing import (
    PromoteProjectResponse,
    PromotionProjectSchema,
    MarketingPerformanceSchema,
    MarketingROISchema
)

router = APIRouter(
    prefix="/builder-marketing",
    tags=["Builder Marketing Tools"]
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
# PROMOTE PROJECT (BUILDER ONLY)
# =====================================================

@router.post(
    "/promote/{project_id}",
    response_model=PromoteProjectResponse
)
async def promote_project(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_builder)
):

    payment = await promote_project_service(
        db,
        project_id,
        current_user.id
    )

    if not payment:
        raise HTTPException(status_code=404, detail="Project not found")

    return {
        "message": "Promotion payment initiated successfully",
        "payment_id": payment.id
    }


# =====================================================
# MY PROMOTIONS (BUILDER ONLY)
# =====================================================

@router.get(
    "/my-promotions",
    response_model=list[PromotionProjectSchema]
)
async def my_promotions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_builder)
):

    return await get_builder_promotions_service(
        db,
        current_user.id
    )


# =====================================================
# FEATURED PROJECTS (PUBLIC)
# =====================================================

@router.get("/featured")
async def featured_projects(
    db: AsyncSession = Depends(get_db)
):

    return await featured_projects_service(db)


# =====================================================
# MARKETING PERFORMANCE (BUILDER ONLY)
# =====================================================

@router.get(
    "/performance/{project_id}",
    response_model=MarketingPerformanceSchema
)
async def marketing_performance(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_builder)
):

    return await marketing_performance_service(
        db,
        project_id
    )


# =====================================================
# MARKETING ROI (BUILDER ONLY)
# =====================================================

@router.get(
    "/roi/{project_id}",
    response_model=MarketingROISchema
)
async def marketing_roi(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_builder)
):

    return await marketing_roi_service(
        db,
        project_id
    )


# =====================================================
# PAYMENT SUCCESS (WEBHOOK / ADMIN)
# =====================================================

@router.post("/payment/{payment_id}/success")
async def payment_success(
    payment_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):

    payment = await complete_payment(db, payment_id)

    if not payment:
        raise HTTPException(404, "Payment not found")

    return {"message": "Payment Received | Project featured successfully"}