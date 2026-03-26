from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.schemas.builder_projects import ALLOWED_PROJECT_STATUS
from app.core.database import get_db
from app.utils.security import get_current_user
from app.models.users import User

from app.services.builder_project_service import (
    create_builder_project,
    get_single_project,
    update_builder_project,
    update_project_status,
    delete_builder_project,
    update_project_rera_details,
    get_project_rera_status
)

from app.schemas.builder_projects import (
    BuilderProjectCreateSchema,
    BuilderProjectUpdateSchema,
    BuilderProjectResponseSchema,
    ProjectReraUpdateSchema,
    ProjectReraStatusSchema
)

router = APIRouter(prefix="/builder-projects", tags=["Builder Project Management"])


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


# ---------------------------------------------------
# CREATE PROJECT (BUILDER ONLY)
# ---------------------------------------------------

@router.post("/", response_model=BuilderProjectResponseSchema)
async def create_project(
    data: BuilderProjectCreateSchema,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_builder)
):
    return await create_builder_project(db, data)


# ---------------------------------------------------
# GET PROJECT (ADMIN ONLY)
# ---------------------------------------------------

@router.get("/{project_id}", response_model=BuilderProjectResponseSchema)
async def get_project(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    project = await get_single_project(db, project_id)

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    return project


# ---------------------------------------------------
# UPDATE PROJECT (BUILDER ONLY)
# ---------------------------------------------------

@router.put("/{project_id}", response_model=BuilderProjectResponseSchema)
async def update_project(
    project_id: UUID,
    data: BuilderProjectUpdateSchema,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_builder)
):
    project = await update_builder_project(db, project_id, data)

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    return project


# ---------------------------------------------------
# CHANGE STATUS (BUILDER ONLY)
# ---------------------------------------------------

@router.patch("/{project_id}/status")
async def change_status(
    project_id: UUID,
    status: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_builder)
):

    status = status.upper()

    if status not in ALLOWED_PROJECT_STATUS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid project status. Allowed: {', '.join(ALLOWED_PROJECT_STATUS)}"
        )

    project = await update_project_status(db, project_id, status)

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    return {"message": "Status updated successfully"}


# ---------------------------------------------------
# DELETE PROJECT (BUILDER ONLY)
# ---------------------------------------------------

@router.delete("/{project_id}")
async def delete_project(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_builder)
):
    deleted = await delete_builder_project(db, project_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Project not found")

    return {"message": "Project deleted successfully"}


# ---------------------------------------------------
# UPDATE PROJECT RERA (BUILDER ONLY)
# ---------------------------------------------------

@router.put("/{project_id}/rera", response_model=ProjectReraStatusSchema)
async def update_project_rera(
    project_id: UUID,
    data: ProjectReraUpdateSchema,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_builder)
):

    project = await update_project_rera_details(db, project_id, data)

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    return project


# ---------------------------------------------------
# GET PROJECT RERA (BUILDER ONLY)
# ---------------------------------------------------

@router.get("/{project_id}/rera", response_model=ProjectReraStatusSchema)
async def get_rera_details(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_builder)
):

    project = await get_project_rera_status(db, project_id)

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    return project