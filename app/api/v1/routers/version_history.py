from uuid import UUID
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.core.database import get_db
from app.services.version_history_service import VersionHistoryService

from app.utils.security import get_current_user
from app.models.users import User
from app.schemas.agreement_version import AgreementVersionResponse

router = APIRouter(
    prefix="/version_history"
)


# ============================
# Latest Agreement Version
# ============================
@router.get(
    "/{agreement_id}/latest",
    response_model=AgreementVersionResponse
)
async def get_latest_version(
    agreement_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    return await VersionHistoryService.get_latest_version(
        db=db,
        agreement_id=agreement_id,
        current_user=current_user
    )


# ============================
# Full Version History
# ============================
@router.get(
    "/{agreement_id}",
    response_model=List[AgreementVersionResponse]
)
async def get_version_history(
    agreement_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    return await VersionHistoryService.get_version_history(
        db=db,
        agreement_id=agreement_id,
        current_user=current_user
    )