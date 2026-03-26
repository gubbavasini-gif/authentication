from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.database import get_db
from app.utils.security import get_current_user
from app.models.users import User

from app.services.builder_performance_service import (
    builder_dashboard_performance
)

router = APIRouter(
    prefix="/builder-performance",
    tags=["Builder Performance"]
)


# ---------------------------------------------------
# ROLE CHECKS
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


# =========================
# SELF BUILDER DASHBOARD
# =========================
@router.get("/dashboard")
async def builder_dashboard_self(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_builder)
):

    return await builder_dashboard_performance(db, current_user.id)


# =========================
# ACCESS BY BUILDER ID (ADMIN ONLY)
# =========================
@router.get("/{builder_id}")
async def builder_dashboard_by_id(
    builder_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):

    data = await builder_dashboard_performance(db, builder_id)

    if not data:
        raise HTTPException(status_code=404, detail="Builder not found")

    return data