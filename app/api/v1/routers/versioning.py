from uuid import UUID
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.agreement import AgreementResponse, AgreementUpdate
from app.services.versioning_service import VersioningService

from app.utils.security import get_current_user
from app.models.users import User

router = APIRouter(
    prefix="/versioning"
)


@router.put("/{agreement_id}", response_model=AgreementResponse)
async def edit_agreement(
    agreement_id: UUID,
    update_data: AgreementUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    agreement = await VersioningService.update_and_version(
        db=db,
        agreement_id=agreement_id,
        update_data=update_data,
        current_user=current_user   # ✅ correct parameter
    )

    return agreement