from fastapi import HTTPException
from sqlalchemy import select

from app.core.config import MODULE_DOCUMENT_MAP
from app.models.verification_requests import VerificationRequests
from app.models.document_verification import DocumentVerification


# ==========================================================
# VALIDATE REQUIRED DOCUMENTS BEFORE RUNNING PIPELINE
# ==========================================================

async def validate_required_documents(db, verification_request_id):

    # ------------------------------------------------------
    # LOAD REQUEST
    # ------------------------------------------------------

    request = await db.get(
        VerificationRequests,
        verification_request_id,
    )

    if not request:
        raise HTTPException(
            status_code=404,
            detail="Verification request not found",
        )

    selected_modules = request.modules_requested or []

    if not selected_modules:
        raise HTTPException(
            status_code=400,
            detail="No verification modules selected",
        )

    # ------------------------------------------------------
    # BUILD REQUIRED DOCUMENT LIST
    # ------------------------------------------------------

    required_documents = set()

    for module in selected_modules:
        docs = MODULE_DOCUMENT_MAP.get(module, [])
        required_documents.update(docs)

    if not required_documents:
        raise HTTPException(
            status_code=400,
            detail="No required documents configured for selected modules",
        )

    # ------------------------------------------------------
    # FETCH ALL UPLOADED DOCUMENTS
    # ------------------------------------------------------

    result = await db.execute(
        select(DocumentVerification.document_type).where(
            DocumentVerification.verification_request_id
            == verification_request_id
        )
    )

    uploaded_documents = {row[0] for row in result.all()}

    # ------------------------------------------------------
    # CHECK MISSING DOCUMENTS
    # ------------------------------------------------------

    missing_documents = required_documents - uploaded_documents

    if missing_documents:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Required documents missing",
                "required_documents": list(required_documents),
                "missing_documents": list(missing_documents),
            },
        )

    return True