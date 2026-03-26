from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from datetime import datetime

from app.models.users import User
from app.models.builder_projects import BuilderProjects

from app.schemas.builder_projects import (
    BuilderProjectCreateSchema,
    BuilderProjectUpdateSchema
)

from app.schemas.builder_projects import ALLOWED_PROJECT_STATUS


# =====================================================
# CREATE PROJECT
# =====================================================

async def create_builder_project(
    db: AsyncSession,
    data: BuilderProjectCreateSchema
):

    # ---- CHECK BUILDER USER EXISTS ----

    builder_result = await db.execute(
        select(User).where(
            User.id == data.builder_id
        )
    )

    builder = builder_result.scalars().first()

    if not builder:
        raise HTTPException(
            status_code=404,
            detail="Builder does not exist"
        )

    try:

        project = BuilderProjects(
            builder_id=data.builder_id,

            project_name=data.project_name,
            project_type=data.project_type,
            description=data.description,

            rera_number=data.rera_number,
            rera_registration_date=data.rera_registration_date,
            rera_expiry_date=data.rera_expiry_date,

            address=data.address,
            city=data.city,
            state=data.state,

            total_units=data.total_units,
            sold_units=data.sold_units,
            available_units=data.available_units,

            project_area_sqft=data.project_area_sqft,

            project_start_date=data.project_start_date,
            expected_completion_date=data.expected_completion_date,

            project_status=data.project_status,

            starting_price=data.starting_price,
            price_range_min=data.price_range_min,
            price_range_max=data.price_range_max,

            amenities=data.amenities,
            images=data.images,

            brochure_url=str(data.brochure_url) if data.brochure_url else None,
            video_url=str(data.video_url) if data.video_url else None,

            escrow_account_active=data.escrow_account_active,
            quarterly_reports_filed=data.quarterly_reports_filed,

            created_at=datetime.utcnow()
        )

        db.add(project)

        await db.commit()
        await db.refresh(project)

        return project

    except Exception as e:

        await db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Failed to create project: {str(e)}"
        )


# =====================================================
# GET SINGLE PROJECT
# =====================================================

async def get_single_project(db: AsyncSession, project_id):

    try:

        result = await db.execute(
            select(BuilderProjects).where(
                BuilderProjects.id == project_id
            )
        )

        return result.scalars().first()

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch project: {str(e)}"
        )


# =====================================================
# UPDATE PROJECT
# =====================================================

async def update_builder_project(
    db: AsyncSession,
    project_id,
    data: BuilderProjectUpdateSchema
):

    try:

        result = await db.execute(
            select(BuilderProjects).where(
                BuilderProjects.id == project_id
            )
        )

        project = result.scalars().first()

        if not project:
            raise HTTPException(
                status_code=404,
                detail="Project not found"
            )

        update_data = data.model_dump(exclude_unset=True)

        if "brochure_url" in update_data and update_data["brochure_url"]:
            update_data["brochure_url"] = str(update_data["brochure_url"])

        if "video_url" in update_data and update_data["video_url"]:
            update_data["video_url"] = str(update_data["video_url"])

        for key, value in update_data.items():
            setattr(project, key, value)

        project.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(project)

        return project

    except HTTPException:
        raise

    except Exception as e:

        await db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Failed to update project: {str(e)}"
        )


# =====================================================
# UPDATE PROJECT STATUS
# =====================================================

async def update_project_status(db: AsyncSession, project_id, status: str):

    try:

        status = status.upper()

        if status not in ALLOWED_PROJECT_STATUS:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid project status. Allowed: {', '.join(ALLOWED_PROJECT_STATUS)}"
            )

        result = await db.execute(
            select(BuilderProjects).where(
                BuilderProjects.id == project_id
            )
        )

        project = result.scalars().first()

        if not project:
            raise HTTPException(
                status_code=404,
                detail="Project not found"
            )

        project.project_status = status
        project.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(project)

        return project

    except HTTPException:
        raise

    except Exception as e:

        await db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Failed to update status: {str(e)}"
        )


# =====================================================
# DELETE PROJECT
# =====================================================

async def delete_builder_project(db: AsyncSession, project_id):

    try:

        result = await db.execute(
            select(BuilderProjects).where(
                BuilderProjects.id == project_id
            )
        )

        project = result.scalars().first()

        if not project:
            raise HTTPException(
                status_code=404,
                detail="Project not found"
            )

        await db.delete(project)
        await db.commit()

        return True

    except HTTPException:
        raise

    except Exception as e:

        await db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete project: {str(e)}"
        )


# =====================================================
# UPDATE RERA DETAILS
# =====================================================

async def update_project_rera_details(
    db: AsyncSession,
    project_id,
    data
):

    try:

        result = await db.execute(
            select(BuilderProjects).where(
                BuilderProjects.id == project_id
            )
        )

        project = result.scalars().first()

        if not project:
            raise HTTPException(
                status_code=404,
                detail="Project not found"
            )

        if data.rera_registration_date is not None:
            project.rera_registration_date = data.rera_registration_date

        if data.rera_expiry_date is not None:
            project.rera_expiry_date = data.rera_expiry_date

        project.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(project)

        return project

    except HTTPException:
        raise

    except Exception as e:

        await db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Failed to update RERA details: {str(e)}"
        )


# =====================================================
# GET RERA STATUS
# =====================================================

async def get_project_rera_status(
    db: AsyncSession,
    project_id
):

    try:

        result = await db.execute(
            select(BuilderProjects).where(
                BuilderProjects.id == project_id
            )
        )

        project = result.scalars().first()

        if not project:
            raise HTTPException(
                status_code=404,
                detail="Project not found"
            )

        return project

    except HTTPException:
        raise

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch RERA details: {str(e)}"
        )