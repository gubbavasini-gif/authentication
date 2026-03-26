from fastapi import HTTPException
from sqlalchemy import select

from app.models.document_verification import DocumentVerification
from app.services.document_verification_service import (
    run_document_verification,
)


# ==========================================================
# FETCH DOCUMENT BY TYPE (OCR AUTO ENSURE)
# ==========================================================

async def get_document_by_type(
    db,
    verification_request_id,
    document_type: str,
):
    """
    Fetch document and ensure OCR verification exists.

    Works for:
    ✔ full pipeline
    ✔ individual module execution
    """

    result = await db.execute(
        select(DocumentVerification).where(
            DocumentVerification.verification_request_id
            == verification_request_id,
            DocumentVerification.document_type == document_type,
        )
    )

    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(
            status_code=400,
            detail=f"{document_type} document not uploaded",
        )

    # --------------------------------------------------
    # AUTO OCR TRIGGER (CRITICAL FIX)
    # --------------------------------------------------
    if document.verification_status == "UPLOADED":

        await run_document_verification(
            db,
            document.id,
        )

        # reload updated record
        await db.refresh(document)

    return document