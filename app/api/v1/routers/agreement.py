from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.agreement import AgreementCreate, AgreementResponse
from app.services.agreement_generation_service import AgreementGenerationService
from app.services.agreement_service import AgreementService

# ✅ ADD THIS (your auth dependency)
from app.utils.security import get_current_user  

router = APIRouter(
    prefix="/agreement",
    tags=["Legal Document Generation"]   # ✅ your requirement
)


@router.post("/", response_model=AgreementResponse)
async def create_agreement(
    data: AgreementCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)   # ✅ FIX
):
    return await AgreementGenerationService.generate_agreement(
        db, data, current_user.id
    )


@router.get("/{agreement_id}", response_model=AgreementResponse)
async def get_agreement(
    agreement_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)   # ✅ FIX
):
    agreement = await AgreementService.get_agreement_by_id(
        db, agreement_id, current_user.id
    )

    if not agreement:
        raise HTTPException(status_code=404, detail="Not found")

    return agreement


@router.get("/")
async def list_agreements(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)   # ✅ FIX
):
    return await AgreementService.get_all_agreements(
        db, current_user.id
    )


@router.get("/{agreement_id}/download/docx")
async def download_docx(
    agreement_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)   # ✅ FIX
):
    agreement = await AgreementService.get_agreement_by_id(
        db, agreement_id, current_user.id
    )

    if not agreement or not agreement.docx_path:
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(
        path=agreement.docx_path,
        filename=f"agreement_{agreement_id}.docx",
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )


@router.get("/{agreement_id}/download/pdf")
async def download_pdf(
    agreement_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)   # ✅ FIX
):
    agreement = await AgreementService.get_agreement_by_id(
        db, agreement_id, current_user.id
    )

    if not agreement or not agreement.pdf_path:
        raise HTTPException(status_code=404, detail="PDF not found")

    return FileResponse(
        path=agreement.pdf_path,
        filename=f"agreement_{agreement_id}.pdf",
        media_type="application/pdf"
    )