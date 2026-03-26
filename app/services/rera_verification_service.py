import uuid
from datetime import datetime

from fastapi import HTTPException
from sqlalchemy import select

from app.models.rera_verification import ReraVerification
from app.models.verification_requests import VerificationRequests
from app.models.listing import PropertyListing

from app.integrations.government_api_client import fetch_rera_details

from app.services.document_fetch_service import get_document_by_type
from app.services.module_access_validator import validate_module_requested


# ==========================================================
# OCR DATA FETCH
# ==========================================================

async def fetch_ocr_rera_data(db, verification_request_id):

    rera_document = await get_document_by_type(
        db,
        verification_request_id,
        "RERA_CERTIFICATE",
    )

    if not rera_document:
        raise HTTPException(
            status_code=400,
            detail="RERA certificate not uploaded",
        )

    ocr_data = rera_document.ocr_extracted_data or {}

    return {
        "rera_number": ocr_data.get("rera_number"),
        "builder_name": ocr_data.get("builder_name"),
        "project_name": ocr_data.get("project_name"),
    }


# ==========================================================
# CROSS REFERENCE ENGINE
# ==========================================================

def cross_reference(property_obj, ocr_data, govt_data):

    govt_rera = govt_data.get("rera_number")
    govt_builder = govt_data.get("builder_name")
    govt_project = govt_data.get("project_name")

    ocr_rera = ocr_data.get("rera_number")
    ocr_builder = ocr_data.get("builder_name")

    rera_match = (
        ocr_rera == govt_rera
        if ocr_rera and govt_rera else True
    )

    builder_match = (
        (ocr_builder or "").lower() == (govt_builder or "").lower()
        if ocr_builder and govt_builder else True
    )

    return {
        "rera_match": rera_match,
        "builder_match": builder_match,
        "govt_project": govt_project,
        "govt_builder": govt_builder,
        "registration_status": govt_data.get("status"),
        "violations": govt_data.get("violations", 0),
        "complaints": govt_data.get("complaints", 0),
    }


# ==========================================================
# STATUS ENGINE
# ==========================================================

def determine_status(result):

    compliance_score = 100
    flags = []

    if not result["rera_match"]:
        compliance_score -= 40
        flags.append("RERA_NUMBER_MISMATCH")

    if not result["builder_match"]:
        compliance_score -= 20
        flags.append("BUILDER_NAME_MISMATCH")

    compliance_score -= result["violations"] * 15
    compliance_score -= result["complaints"] * 5

    if result["registration_status"] != "ACTIVE":
        compliance_score -= 30
        flags.append("RERA_EXPIRED")

    if compliance_score >= 80:
        status = "FULLY_VERIFIED"
    elif compliance_score >= 50:
        status = "PARTIALLY_VERIFIED"
    else:
        status = "VERIFICATION_FAILED"

    return status, flags, max(compliance_score, 0)


# ==========================================================
# FETCH EXISTING RECORD (UPSERT SUPPORT)
# ==========================================================

async def get_existing_record(db, verification_request_id):

    result = await db.execute(
        select(ReraVerification).where(
            ReraVerification.verification_request_id
            == verification_request_id
        )
    )

    return result.scalars().first()


# ==========================================================
# MAIN WORKFLOW
# ==========================================================

async def run_rera_verification(db, verification_request_id):

    # ----------------------------------
    # MODULE ACCESS VALIDATION
    # ----------------------------------

    await validate_module_requested(
        db,
        verification_request_id,
        "rera",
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
    # OCR DATA
    # ----------------------------------

    ocr_data = await fetch_ocr_rera_data(
        db,
        verification_request_id
    )

    # ----------------------------------
    # GOVT API
    # ----------------------------------

    api_response = await fetch_rera_details(
    ocr_data.get("rera_number")
    )
    govt_data = api_response.get("data") or {}
    # ----------------------------------
    # CROSS REFERENCE
    # ----------------------------------

    cross_result = cross_reference(
        property_obj,
        ocr_data,
        govt_data,
    )

    # ----------------------------------
    # STATUS ENGINE
    # ----------------------------------

    status, flags, compliance_score = determine_status(
        cross_result
    )

    # ----------------------------------
    # UPSERT RECORD
    # ----------------------------------

    existing = await get_existing_record(
        db,
        verification_request_id,
    )

    if existing:

        existing.project_name = cross_result["govt_project"]
        existing.builder_name = cross_result["govt_builder"]

        existing.response_payload = govt_data

        existing.total_units = govt_data.get("total_units")
        existing.sold_units = govt_data.get("sold_units")
        existing.available_units = govt_data.get("available_units")

        existing.project_area_sqft = govt_data.get("project_area")

        existing.rera_registration_status = cross_result["registration_status"]

        existing.buyer_complaints_count = cross_result["complaints"]
        existing.violation_count = cross_result["violations"]

        existing.compliance_score = compliance_score
        existing.verification_status = status
        existing.risk_flags = flags

        existing.verified_at = datetime.utcnow()

        await db.commit()
        await db.refresh(existing)

        return existing

    verification = ReraVerification(

        id=uuid.uuid4(),

        verification_request_id=request.id,
        property_id=property_obj.id,

        project_id=None,

        rera_number=ocr_data.get("rera_number"),
        rera_state=property_obj.state,

        project_name=cross_result["govt_project"],
        builder_name=cross_result["govt_builder"],

        api_provider="RERA_PORTAL",

        response_payload=govt_data,

        project_type="RESIDENTIAL",

        total_units=govt_data.get("total_units"),
        sold_units=govt_data.get("sold_units"),
        available_units=govt_data.get("available_units"),

        project_area_sqft=govt_data.get("project_area"),

        rera_registration_status=cross_result["registration_status"],

        registration_date=govt_data.get("registration_date"),
        expiry_date=govt_data.get("expiry_date"),
        project_completion_date=govt_data.get("completion_date"),

        escrow_account_active=True,
        quarterly_reports_filed=True,

        buyer_complaints_count=cross_result["complaints"],
        violation_count=cross_result["violations"],

        compliance_score=compliance_score,
        verification_status=status,

        risk_flags=flags,

        verified_at=datetime.utcnow(),
    )

    db.add(verification)

    await db.commit()
    await db.refresh(verification)

    return verification