import uuid
from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import select

from app.models.encumbrance_verification import EncumbranceVerification
from app.models.verification_requests import VerificationRequests
from app.models.listing import PropertyListing

from app.integrations.government_api_client import fetch_igrs_ec

from app.services.document_fetch_service import get_document_by_type
from app.services.module_access_validator import validate_module_requested


# ==========================================================
# OCR DATA FETCH
# ==========================================================

async def fetch_ocr_ec_data(db, verification_request_id):

    ec_document = await get_document_by_type(
        db,
        verification_request_id,
        "ENCUMBRANCE_CERTIFICATE",
    )

    if not ec_document:
        raise HTTPException(
            status_code=400,
            detail="Encumbrance certificate not uploaded",
        )

    return {
        "period_from": getattr(ec_document, "ec_period_from", None),
        "period_to": getattr(ec_document, "ec_period_to", None),
        "transactions_count": getattr(ec_document, "ec_transactions_count", None),
    }


# ==========================================================
# CROSS REFERENCE ENGINE
# ==========================================================

def cross_reference(property_obj, ocr_data, govt_data):

    govt_transactions = govt_data.get("transactions") or []
    govt_count = len(govt_transactions)

    ocr_count = ocr_data.get("transactions_count")

    try:
        ocr_count = int(ocr_count) if ocr_count is not None else None
    except Exception:
        ocr_count = None

    transaction_match = (
        ocr_count == govt_count
        if ocr_count is not None else True
    )

    active_mortgages = govt_data.get("active_mortgages") or 0

    encumbrances_found = active_mortgages > 0
    suspicious_frequency = govt_count > 5

    return {
        "transaction_match": transaction_match,
        "encumbrances_found": encumbrances_found,
        "active_mortgages": active_mortgages,
        "suspicious_frequency": suspicious_frequency,
        "govt_transactions": govt_transactions,
        "govt_count": govt_count,
    }


# ==========================================================
# STATUS DETERMINATION
# ==========================================================

def determine_status(result):

    if result["encumbrances_found"]:
        return "ENCUMBERED", ["ACTIVE_MORTGAGE_FOUND"]

    if not result["transaction_match"]:
        return "UNDER_REVIEW", ["OCR_API_TRANSACTION_MISMATCH"]

    if result["suspicious_frequency"]:
        return "UNDER_REVIEW", ["HIGH_TRANSACTION_FREQUENCY"]

    return "CLEAR_TITLE", []


# ==========================================================
# FETCH EXISTING RECORD (UPSERT SUPPORT)
# ==========================================================

async def get_existing_record(db, verification_request_id):

    result = await db.execute(
        select(EncumbranceVerification).where(
            EncumbranceVerification.verification_request_id
            == verification_request_id
        )
    )

    return result.scalars().first()


# ==========================================================
# MAIN WORKFLOW
# ==========================================================

async def run_encumbrance_verification(db, verification_request_id):

    # ----------------------------------
    # MODULE ACCESS VALIDATION
    # ----------------------------------
    await validate_module_requested(
        db,
        verification_request_id,
        "encumbrance",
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
    ocr_data = await fetch_ocr_ec_data(
        db,
        verification_request_id
    )

    # ----------------------------------
    # GOVT API
    # ----------------------------------
    api_response = await fetch_igrs_ec(property_obj)

    govt_data = api_response.get("data") or {}

    # DEV SAFE DEFAULTS
    govt_data.setdefault("transactions", [])
    govt_data.setdefault("active_mortgages", 0)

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
    ec_status, flags = determine_status(cross_result)

    today = datetime.utcnow().date()

    # ----------------------------------
    # UPSERT RECORD
    # ----------------------------------
    existing = await get_existing_record(
        db,
        verification_request_id,
    )

    if existing:

        existing.response_payload = govt_data
        existing.total_transactions_found = cross_result["govt_count"]
        existing.transactions = cross_result["govt_transactions"]
        existing.active_mortgages = cross_result["active_mortgages"]
        existing.suspicious_transaction_frequency = cross_result["suspicious_frequency"]
        existing.encumbrances_found = cross_result["encumbrances_found"]
        existing.ec_status = ec_status
        existing.flags = flags
        existing.verified_at = datetime.utcnow()

        await db.commit()
        await db.refresh(existing)

        return existing

    verification = EncumbranceVerification(

        id=uuid.uuid4(),
        verification_request_id=request.id,
        property_id=property_obj.id,

        survey_number=property_obj.survey_number,
        registration_district=property_obj.district,

        sub_registrar_office="AUTO_SRO",

        verification_period_years=30,

        from_date=today - timedelta(days=30 * 365),
        to_date=today,

        response_payload=govt_data,

        total_transactions_found=cross_result["govt_count"],
        transactions=cross_result["govt_transactions"],

        last_sale_deed_date=None,
        last_sale_value=None,

        active_mortgages=cross_result["active_mortgages"],
        mortgage_amount=None,
        lender_details=None,

        suspicious_transaction_frequency=cross_result["suspicious_frequency"],
        pending_litigations=False,

        encumbrances_found=cross_result["encumbrances_found"],

        ec_status=ec_status,

        status_description="OCR + IGRS EC cross verification completed",

        flags=flags,

        verified_at=datetime.utcnow(),
    )

    db.add(verification)

    await db.commit()
    await db.refresh(verification)

    return verification