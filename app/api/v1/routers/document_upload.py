from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.utils.security import get_current_user
from app.models.users import User

from app.services.document_upload_service import upload_document

router = APIRouter(
    prefix="/documents",
    tags=["Property Verification Document Upload"],
)


# ---------------------------------------------------
# BUYER ROLE CHECK
# ---------------------------------------------------

async def get_current_buyer(
    current_user: User = Depends(get_current_user)
):
    if current_user.user_type != "buyer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only buyers can upload verification documents"
        )
    return current_user


# ---------------------------------------------------
# UPLOAD DOCUMENT
# ---------------------------------------------------

@router.post("/upload")
async def upload_document_route(
    property_id: str = Form(...),
    document_type: str = Form(...),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_buyer),
):

    document = await upload_document(
        db=db,
        property_id=property_id,
        document_type=document_type,
        file=file,
    )

    return {
        "message": "Document uploaded successfully",
        "document_id": document.id,
        "status": document.verification_status,
    }