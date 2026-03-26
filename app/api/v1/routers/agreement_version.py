from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.agreement import AgreementUpdate
from app.schemas.agreement_version import AgreementVersionResponse
from app.services.versioning_service import VersioningService

from app.utils.security import get_current_user
from app.models.users import User

router = APIRouter(
    prefix="/templates"
)


@router.put("/{agreement_id}")
async def update_agreement_version(
    agreement_id: UUID,
    update_data: AgreementUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update agreement and create a new version.
    Only authenticated users can update.
    """

    return await VersioningService.update_and_version(
        db=db,
        agreement_id=agreement_id,
        update_data=update_data,
        user_id=current_user.id   # useful for audit trail
    )


@router.get("/{agreement_id}", response_model=list[AgreementVersionResponse])
async def get_all_versions(
    agreement_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get all versions of an agreement.
    """

    return await VersioningService.get_versions(
        db,
        agreement_id
    )


@router.get(
    "/{agreement_id}/{version_number}",
    response_model=AgreementVersionResponse
)
async def get_specific_version(
    agreement_id: UUID,
    version_number: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get a specific version of an agreement.
    """

    return await VersioningService.get_specific_version(
        db,
        agreement_id,
        version_number
    )