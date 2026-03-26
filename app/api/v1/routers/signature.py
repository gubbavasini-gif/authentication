from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.signature import SignatureResponse
from app.services.signature_service import SignatureService

from app.utils.security import get_current_user
from app.models.users import User

router = APIRouter(
    prefix="/signature"
)


@router.post("/{agreement_id}/sign/{role}", response_model=SignatureResponse)
async def sign_agreement(
    agreement_id: UUID,
    role: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    return await SignatureService.sign_agreement(
        db=db,
        agreement_id=agreement_id,
        role=role,
        current_user=current_user
    )