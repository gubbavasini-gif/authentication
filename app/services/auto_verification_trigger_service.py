from sqlalchemy import select

from app.models.verification_requests import VerificationRequests
from app.models.document_verification import DocumentVerification

from app.core.config import MODULE_DOCUMENT_MAP


# ==========================================================
# CHECK IF ALL REQUIRED DOCS EXIST
# ==========================================================

async def all_required_documents_uploaded(db, verification_request):

    required_docs = set()

    selected_modules = verification_request.modules_requested or []

    for module in selected_modules:
        docs = MODULE_DOCUMENT_MAP.get(module, [])
        required_docs.update(docs)

    if not required_docs:
        return False

    result = await db.execute(
        select(DocumentVerification.document_type).where(
            DocumentVerification.verification_request_id
            == verification_request.id
        )
    )

    uploaded_docs = {row[0] for row in result.all()}

    return required_docs.issubset(uploaded_docs)


# ==========================================================
# VALIDATE BEFORE RUNNING VERIFICATION
# ==========================================================

async def validate_documents_before_pipeline(
    db,
    verification_request_id,
):

    request = await db.get(
        VerificationRequests,
        verification_request_id,
    )

    if not request:
        return False, "Verification request not found"

    ready = await all_required_documents_uploaded(
        db,
        request,
    )

    if not ready:
        return False, "All required documents are not uploaded"

    return True, "All required documents uploaded"