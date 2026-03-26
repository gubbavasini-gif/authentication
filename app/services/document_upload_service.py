import uuid
import os
from datetime import datetime

from fastapi import UploadFile, HTTPException
from sqlalchemy import select

from app.models.document_verification import DocumentVerification
from app.models.property_documents import PropertyDocuments
from app.models.verification_requests import VerificationRequests

from app.core.config import MODULE_DOCUMENT_MAP


UPLOAD_DIR = "uploads"


# ==========================================================
# HELPER — ALLOWED DOCUMENTS FROM MODULES
# ==========================================================

def get_allowed_documents(modules_requested):

    allowed_documents = set()

    for module in modules_requested or []:
        allowed_documents.update(
            MODULE_DOCUMENT_MAP.get(module, [])
        )

    return allowed_documents


# ==========================================================
# MAIN UPLOAD SERVICE
# ==========================================================

async def upload_document(
    db,
    property_id,
    document_type,
    file: UploadFile,
):

    # --------------------------------------------------
    # FIND ACTIVE VERIFICATION REQUEST
    # --------------------------------------------------
    result = await db.execute(
        select(VerificationRequests).where(
            VerificationRequests.property_id == property_id
        )
    )

    verification_request = result.scalar_one_or_none()

    if not verification_request:
        raise HTTPException(
            status_code=404,
            detail="No verification request found for property",
        )

    # --------------------------------------------------
    # VALIDATE DOCUMENT TYPE AGAINST REQUESTED MODULES
    # --------------------------------------------------
    allowed_documents = get_allowed_documents(
        verification_request.modules_requested
    )

    if document_type not in allowed_documents:
        raise HTTPException(
            status_code=400,
            detail=(
                f"{document_type} is not allowed for requested modules. "
                f"Allowed documents: {list(allowed_documents)}"
            ),
        )

    # --------------------------------------------------
    # PREVENT DUPLICATE DOCUMENT TYPE
    # --------------------------------------------------
    existing_result = await db.execute(
        select(PropertyDocuments).where(
            PropertyDocuments.property_id == property_id,
            PropertyDocuments.document_type == document_type,
        )
    )

    existing_doc = existing_result.scalar_one_or_none()

    if existing_doc:
        raise HTTPException(
            status_code=400,
            detail=f"{document_type} already uploaded for this property",
        )

    # --------------------------------------------------
    # SAVE FILE
    # --------------------------------------------------
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    file_id = str(uuid.uuid4())
    file_path = f"{UPLOAD_DIR}/{file_id}_{file.filename}"

    with open(file_path, "wb") as buffer:
        buffer.write(await file.read())

    file_size = os.path.getsize(file_path)

    # --------------------------------------------------
    # INSERT INTO PROPERTY DOCUMENTS (MASTER STORAGE)
    # --------------------------------------------------
    property_document = PropertyDocuments(
        id=uuid.uuid4(),
        property_id=property_id,
        document_type=document_type,
        document_url=file_path,
        document_name=file.filename,
        file_size_bytes=file_size,
        is_verified=False,
        uploaded_at=datetime.utcnow(),
        uploaded_by=verification_request.user_id,
    )

    db.add(property_document)
    await db.flush()

    # --------------------------------------------------
    # INSERT DOCUMENT VERIFICATION RECORD
    # --------------------------------------------------
    document = DocumentVerification(
        id=uuid.uuid4(),
        verification_request_id=verification_request.id,
        property_id=property_id,
        user_id=verification_request.user_id,
        document_type=document_type,
        document_url=file_path,
        file_name=file.filename,
        file_size_bytes=file_size,
        upload_date=datetime.utcnow(),
        verification_status="UPLOADED",
    )

    db.add(document)

    await db.commit()
    await db.refresh(document)

    # --------------------------------------------------
    # NOTE:
    # Verification pipeline is NOT triggered automatically.
    # It will run only when the user calls the pipeline API.
    # --------------------------------------------------

    return document