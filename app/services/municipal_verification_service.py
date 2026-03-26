import uuid
from datetime import datetime

from fastapi import HTTPException
from sqlalchemy import select

from app.models.municipal_verification import MunicipalVerification
from app.models.verification_requests import VerificationRequests
from app.models.listing import PropertyListing

from app.integrations.government_api_client import fetch_municipal_approval

from app.services.document_fetch_service import get_document_by_type
from app.services.module_access_validator import validate_module_requested


# ----------------------------------------------------------
# OCR FETCH (DOCUMENT TYPE AWARE)
# ----------------------------------------------------------

async def fetch_ocr_municipal_data(db, verification_request_id):

    layout_document = await get_document_by_type(
        db,
        verification_request_id,
        "LAYOUT_APPROVAL",
    )

    if not layout_document:
        raise HTTPException(
            status_code=400,
            detail="Layout approval document not uploaded",
        )

    return layout_document.ocr_extracted_data or {}


# ----------------------------------------------------------
# STATUS LOGIC
# ----------------------------------------------------------

def determine_status(govt_data):

    status = govt_data.get("status")

    if status == "APPROVED":
        return "APPROVED", []

    if status == "PENDING":
        return "UNDER_REVIEW", ["APPROVAL_PENDING"]

    if status == "REJECTED":
        return "REJECTED", ["APPROVAL_REJECTED"]

    return "UNAPPROVED", ["NOT_APPROVED"]


# ----------------------------------------------------------
# FETCH EXISTING RECORD (UPSERT SUPPORT)
# ----------------------------------------------------------

async def get_existing_record(db, verification_request_id):

    result = await db.execute(
        select(MunicipalVerification).where(
            MunicipalVerification.verification_request_id
            == verification_request_id
        )
    )

    return result.scalars().first()


# ----------------------------------------------------------
# MAIN WORKFLOW
# ----------------------------------------------------------

async def run_municipal_verification(db, verification_request_id):

    # ----------------------------------
    # MODULE ACCESS VALIDATION
    # ----------------------------------
    await validate_module_requested(
        db,
        verification_request_id,
        "municipal",
    )

    # ----------------------------------
    # LOAD REQUEST
    # ----------------------------------
    request = await db.get(
        VerificationRequests,
        verification_request_id
    )

    if not request:
        raise HTTPException(
            status_code=404,
            detail="Verification request not found"
        )

    # ----------------------------------
    # LOAD PROPERTY
    # ----------------------------------
    property_obj = await db.get(
        PropertyListing,
        request.property_id
    )

    if not property_obj:
        raise HTTPException(
            status_code=404,
            detail="Property not found"
        )

    # ----------------------------------
    # OCR VALIDATION
    # ----------------------------------
    await fetch_ocr_municipal_data(
        db,
        verification_request_id
    )

    # ----------------------------------
    # GOVERNMENT API
    # ----------------------------------
    api_response = await fetch_municipal_approval(property_obj)

    govt_data = api_response.get("data") or {}

    # SAFE DEFAULTS (DEV MODE FALLBACK)
    govt_data.setdefault("authority", "UNKNOWN_AUTHORITY")
    govt_data.setdefault("status", "UNKNOWN")

    # ----------------------------------
    # STATUS ENGINE
    # ----------------------------------
    approval_status, flags = determine_status(govt_data)

    # ----------------------------------
    # UPSERT RECORD
    # ----------------------------------
    existing = await get_existing_record(
        db,
        verification_request_id,
    )

    if existing:

        existing.authority = govt_data.get("authority")
        existing.approval_status = approval_status
        existing.flags = flags
        existing.notes = "Municipal approval verified via govt API"
        existing.response_payload = govt_data
        existing.verified_at = datetime.utcnow()

        await db.commit()
        await db.refresh(existing)

        return existing

    verification = MunicipalVerification(

        id=uuid.uuid4(),

        verification_request_id=request.id,
        property_id=property_obj.id,

        authority=govt_data.get("authority"),

        approval_status=approval_status,

        flags=flags,

        notes="Municipal approval verified via govt API",

        response_payload=govt_data,

        verified_at=datetime.utcnow(),
    )

    db.add(verification)

    await db.commit()
    await db.refresh(verification)

    return verification