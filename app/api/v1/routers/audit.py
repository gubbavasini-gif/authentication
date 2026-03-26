from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.core.database import get_db
from app.schemas.audit_trail import AuditTrailResponse
from app.services.audit_service import AuditService
from app.services.agreement_service import AgreementService

from app.utils.security import get_current_user
from app.models.users import User

router = APIRouter(
    prefix="/audit"
)


@router.get(
    "/agreement/{agreement_id}",
    response_model=List[AuditTrailResponse]
)
async def get_audit_by_agreement(
    agreement_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get audit trail for an agreement.
    Only buyer, seller, or admin can access.
    """

    # Fetch agreement with user filtering
    agreement = await AgreementService.get_agreement_by_id(
        db=db,
        agreement_id=agreement_id,
        user_id=current_user.id
    )

    if not agreement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agreement not found or access denied"
        )

    audits = await AuditService.get_by_agreement(db, agreement_id)

    return audits