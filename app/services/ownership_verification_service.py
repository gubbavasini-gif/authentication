from datetime import datetime
from decimal import Decimal
from difflib import SequenceMatcher

from fastapi import HTTPException
from sqlalchemy import select

from app.models.ownership_verification import OwnershipVerification
from app.models.verification_requests import VerificationRequests
from app.models.listing import PropertyListing
from app.models.users import User

from app.integrations.government_api_client import fetch_dharani_ownership

from app.services.document_fetch_service import get_document_by_type
from app.services.module_access_validator import validate_module_requested


# ==========================================================
# HELPERS
# ==========================================================

def calculate_similarity(value1: str, value2: str) -> Decimal:

    if not value1 or not value2:
        return Decimal("0.00")

    score = SequenceMatcher(
        None,
        value1.lower(),
        value2.lower(),
    ).ratio()

    return Decimal(str(round(score * 100, 2)))


# ==========================================================
# OCR DATA FETCH
# ==========================================================

async def fetch_ocr_data(db, verification_request_id):

    sale_deed = await get_document_by_type(
        db,
        verification_request_id,
        "SALE_DEED",
    )

    if not sale_deed:
        raise HTTPException(
            status_code=400,
            detail="Sale deed document not uploaded",
        )

    return sale_deed.ocr_extracted_data or {}


# ==========================================================
# CROSS REFERENCE ENGINE
# ==========================================================

def cross_reference(property_owner, property_obj, ocr_data, govt_data):

    govt_owner = govt_data.get("pattadar_name")
    govt_extent = govt_data.get("extent")

    property_survey = property_obj.survey_number

    ocr_owner = ocr_data.get("owner_name")
    ocr_survey = ocr_data.get("survey_number")
    ocr_extent = ocr_data.get("extent")

    similarity_score = calculate_similarity(
        property_owner or "",
        govt_owner or "",
    )

    owner_match = similarity_score >= 80

    survey_match = (
        property_survey == ocr_survey
        if ocr_survey else True
    )

    extent_match = (
        Decimal(str(ocr_extent)) == Decimal(str(govt_extent))
        if ocr_extent and govt_extent else True
    )

    return {
        "govt_owner": govt_owner,
        "similarity_score": similarity_score,
        "owner_match": owner_match,
        "survey_match": survey_match,
        "extent_match": extent_match,
    }


# ==========================================================
# STATUS DETERMINATION
# ==========================================================

def determine_status(result):

    matches = sum([
        result["owner_match"],
        result["survey_match"],
        result["extent_match"],
    ])

    if matches == 3:
        return "FULLY_VERIFIED", []

    if matches == 2:
        return "PARTIALLY_VERIFIED", ["MINOR_DATA_MISMATCH"]

    if matches == 1:
        return "UNDER_REVIEW", ["MULTIPLE_MISMATCHES"]

    return "VERIFICATION_FAILED", ["MAJOR_DATA_CONFLICT"]


# ==========================================================
# GET EXISTING RECORD (UPSERT SUPPORT)
# ==========================================================

async def get_existing_record(db, verification_request_id):

    result = await db.execute(
        select(OwnershipVerification).where(
            OwnershipVerification.verification_request_id
            == verification_request_id
        )
    )

    return result.scalars().first()


# ==========================================================
# MAIN WORKFLOW
# ==========================================================

async def run_ownership_verification(db, verification_request_id):

    # ----------------------------------
    # STEP 0 — MODULE ACCESS VALIDATION
    # ----------------------------------

    await validate_module_requested(
        db,
        verification_request_id,
        "ownership",
    )

    # ----------------------------------
    # STEP 1 — LOAD REQUEST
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
    # STEP 2 — LOAD PROPERTY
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
    # STEP 3 — FETCH OWNER (SELLER)
    # ----------------------------------

    seller_result = await db.execute(
        select(User).where(
            User.id == property_obj.seller_id
        )
    )

    seller = seller_result.scalars().first()

    property_owner = seller.full_name if seller else None

    # ----------------------------------
    # STEP 4 — OCR DATA
    # ----------------------------------

    ocr_data = await fetch_ocr_data(
        db,
        verification_request_id
    )

    # ----------------------------------
    # STEP 5 — GOVT API
    # ----------------------------------

    api_response = await fetch_dharani_ownership(property_obj)

    govt_data = api_response.get("data", {})
    response_time = api_response.get("response_time_ms", 0)
    status_code = api_response.get("status_code", 200)

    # ----------------------------------
    # STEP 6 — CROSS REFERENCE
    # ----------------------------------

    cross_result = cross_reference(
        property_owner,
        property_obj,
        ocr_data,
        govt_data,
    )

    # ----------------------------------
    # STEP 7 — STATUS
    # ----------------------------------

    status, flags = determine_status(cross_result)

    # ----------------------------------
    # STEP 8 — UPSERT SAVE RESULT
    # ----------------------------------

    existing = await get_existing_record(
        db,
        verification_request_id,
    )

    if existing:

        existing.response_payload = govt_data
        existing.api_response_time_ms = response_time
        existing.api_status_code = status_code

        existing.pattadar_name = cross_result["govt_owner"]
        existing.owner_name_match = cross_result["owner_match"]
        existing.owner_name_similarity_score = cross_result["similarity_score"]

        existing.survey_number_match = cross_result["survey_match"]
        existing.extent_match = cross_result["extent_match"]

        existing.verification_status = status
        existing.flags = flags

        existing.verified_at = datetime.utcnow()
        existing.verified_by = "SYSTEM"

        await db.commit()
        await db.refresh(existing)

        return existing

    verification = OwnershipVerification(

        verification_request_id=request.id,
        property_id=property_obj.id,

        api_provider="DHARANI",
        api_endpoint="/ownership/search",

        request_payload={
            "survey_number": property_obj.survey_number
        },

        response_payload=govt_data,
        api_response_time_ms=response_time,
        api_status_code=status_code,

        pattadar_name=cross_result["govt_owner"],
        owner_name_match=cross_result["owner_match"],
        owner_name_similarity_score=cross_result["similarity_score"],

        survey_number_match=cross_result["survey_match"],
        extent_match=cross_result["extent_match"],

        verification_status=status,
        verification_notes="OCR + Govt API cross verification completed",
        flags=flags,

        verified_at=datetime.utcnow(),
        verified_by="SYSTEM",
    )

    db.add(verification)

    await db.commit()
    await db.refresh(verification)

    return verification