import uuid
from datetime import datetime

from fastapi import HTTPException
from sqlalchemy import select

from app.models.utility_verification import UtilityVerification
from app.models.verification_requests import VerificationRequests
from app.models.listing import PropertyListing

from app.integrations.government_api_client import (
    fetch_electricity_details,
    fetch_water_connection,
)

from app.services.document_fetch_service import get_document_by_type
from app.services.module_access_validator import validate_module_requested


# ----------------------------------------------------------
# OCR FETCH
# ----------------------------------------------------------

async def fetch_ocr_utility_data(db, verification_request_id):

    utility_document = await get_document_by_type(
        db,
        verification_request_id,
        "UTILITY_BILL",
    )

    if not utility_document:
        raise HTTPException(
            status_code=400,
            detail="Utility bill document not uploaded",
        )

    return utility_document.ocr_extracted_data or {}


# ----------------------------------------------------------
# STATUS LOGIC
# ----------------------------------------------------------

def determine_overall_status(electricity, water):

    flags = []

    electricity_dues = electricity.get("dues", 0)
    water_dues = water.get("dues", 0)

    electricity_status = electricity.get("status", "UNKNOWN")
    water_status = water.get("status", "UNKNOWN")

    if electricity_dues > 0:
        flags.append("ELECTRICITY_DUES_PENDING")

    if water_dues > 0:
        flags.append("WATER_DUES_PENDING")

    if electricity_status != "ACTIVE":
        flags.append("ELECTRICITY_INACTIVE")

    if water_status != "ACTIVE":
        flags.append("WATER_INACTIVE")

    if flags:
        return "DUES_PENDING", flags

    return "ACTIVE_CONNECTION", []


# ----------------------------------------------------------
# FETCH EXISTING RECORD
# ----------------------------------------------------------

async def get_existing_record(db, verification_request_id):

    result = await db.execute(
        select(UtilityVerification).where(
            UtilityVerification.verification_request_id
            == verification_request_id
        )
    )

    return result.scalars().first()


# ----------------------------------------------------------
# MAIN WORKFLOW
# ----------------------------------------------------------

async def run_utility_verification(db, verification_request_id):

    await validate_module_requested(
        db,
        verification_request_id,
        "utility",
    )

    request = await db.get(VerificationRequests, verification_request_id)

    if not request:
        raise HTTPException(404, "Verification request not found")

    property_obj = await db.get(PropertyListing, request.property_id)

    if not property_obj:
        raise HTTPException(404, "Property not found")

    await fetch_ocr_utility_data(db, verification_request_id)

    electricity_api = await fetch_electricity_details(property_obj)
    water_api = await fetch_water_connection(property_obj)

    electricity = electricity_api.get("data", {})
    water = water_api.get("data", {})

    overall_status, flags = determine_overall_status(
        electricity,
        water,
    )

    existing = await get_existing_record(
        db,
        verification_request_id,
    )

    if existing:

        existing.electricity_service_number = electricity.get("service_number")
        existing.electricity_provider = electricity.get("provider")
        existing.electricity_connection_status = electricity.get("status")
        existing.sanctioned_load_kw = electricity.get("load_kw")
        existing.connection_type = electricity.get("connection_type")
        existing.electricity_pending_dues = electricity.get("dues")
        existing.last_bill_date = electricity.get("last_bill_date")

        existing.water_service_number = water.get("service_number")
        existing.water_provider = water.get("provider")
        existing.water_connection_status = water.get("status")
        existing.water_pending_dues = water.get("dues")

        existing.overall_utility_status = overall_status
        existing.flags = flags
        existing.verified_at = datetime.utcnow()

        await db.commit()
        await db.refresh(existing)

        return existing

    verification = UtilityVerification(
        id=uuid.uuid4(),
        verification_request_id=request.id,
        property_id=property_obj.id,
        electricity_service_number=electricity.get("service_number"),
        electricity_provider=electricity.get("provider"),
        electricity_connection_status=electricity.get("status"),
        sanctioned_load_kw=electricity.get("load_kw"),
        connection_type=electricity.get("connection_type"),
        electricity_pending_dues=electricity.get("dues"),
        last_bill_date=electricity.get("last_bill_date"),
        water_service_number=water.get("service_number"),
        water_provider=water.get("provider"),
        water_connection_status=water.get("status"),
        water_pending_dues=water.get("dues"),
        overall_utility_status=overall_status,
        flags=flags,
        verified_at=datetime.utcnow(),
    )

    db.add(verification)
    await db.commit()
    await db.refresh(verification)

    return verification