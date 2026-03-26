import uuid
from datetime import datetime

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.verification_requests import VerificationRequests
from app.models.listing import PropertyListing

from app.schemas.verification_requests import (
    VerificationRequestCreateSchema,
)


# =====================================================
# CREATE VERIFICATION REQUEST
# =====================================================

async def create_verification_request(
    db: AsyncSession,
    user_id,
    data: VerificationRequestCreateSchema,
):

    property_obj = await db.get(PropertyListing, data.property_id)

    if not property_obj:
        raise HTTPException(
            status_code=404,
            detail="Property not found. Invalid property_id.",
        )

    # Prevent multiple active requests
    result = await db.execute(
        select(VerificationRequests).where(
            VerificationRequests.property_id == data.property_id,
            VerificationRequests.status.in_(["UPLOAD_PENDING", "PROCESSING"]),
        )
    )

    existing_request = result.scalars().first()

    if existing_request:
        raise HTTPException(
            status_code=400,
            detail="Active verification request already exists.",
        )

    request = VerificationRequests(
        id=uuid.uuid4(),
        property_id=data.property_id,
        user_id=user_id,

        request_type=data.request_type,

        state=data.state,
        district=data.district,
        mandal=data.mandal,
        village=data.village,
        survey_number=data.survey_number,

        status="UPLOAD_PENDING",
        priority=data.priority or 1,

        modules_requested=data.modules_requested,
        modules_completed=[],
        modules_failed=[],
        modules_pending=data.modules_requested.copy(),

        overall_verification_status="UNDER_REVIEW",

        retry_count=0,
        max_retries=3,

        report_generated=False,

        created_at=datetime.utcnow(),
    )

    db.add(request)
    await db.commit()
    await db.refresh(request)

    return request


# =====================================================
# GET SINGLE REQUEST
# =====================================================

async def get_verification_request(db: AsyncSession, request_id):

    result = await db.execute(
        select(VerificationRequests).where(
            VerificationRequests.id == request_id
        )
    )

    return result.scalars().first()


# =====================================================
# GET USER REQUESTS
# =====================================================

async def get_user_requests(db: AsyncSession, user_id):

    result = await db.execute(
        select(VerificationRequests).where(
            VerificationRequests.user_id == user_id
        )
    )

    return result.scalars().all()


# =====================================================
# MARK MODULE COMPLETED
# =====================================================

async def mark_module_completed(
    db: AsyncSession,
    request_id,
    module_name: str,
):

    request = await get_verification_request(db, request_id)

    if not request:
        raise HTTPException(404, "Verification request not found")

    completed = request.modules_completed or []
    pending = request.modules_pending or []

    # Add module to completed
    if module_name not in completed:
        completed.append(module_name)

    # Remove module from pending
    if module_name in pending:
        pending.remove(module_name)

    request.modules_completed = completed
    request.modules_pending = pending

    request.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(request)

    return request


# =====================================================
# MARK MODULE FAILED
# =====================================================

async def mark_module_failed(
    db: AsyncSession,
    request_id,
    module_name: str,
    error_message: str,
):

    request = await get_verification_request(db, request_id)

    if not request:
        raise HTTPException(404, "Verification request not found")

    failed = request.modules_failed or []
    pending = request.modules_pending or []
    errors = request.error_messages or []

    if module_name not in failed:
        failed.append(module_name)

    if module_name in pending:
        pending.remove(module_name)

    errors.append(error_message)

    request.modules_failed = failed
    request.modules_pending = pending
    request.error_messages = errors

    request.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(request)

    return request


# =====================================================
# COMPLETE VERIFICATION
# =====================================================

async def complete_verification(
    db: AsyncSession,
    request_id,
    verification_score: int,
    risk_level: str,
    final_status: str,
):

    request = await get_verification_request(db, request_id)

    if not request:
        raise HTTPException(404, "Verification request not found")

    request.completed_at = datetime.utcnow()
    request.status = "COMPLETED"

    request.verification_score = verification_score
    request.risk_level = risk_level
    request.overall_verification_status = final_status

    if request.started_at:
        request.processing_time_seconds = int(
            (request.completed_at - request.started_at).total_seconds()
        )

    request.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(request)

    return request


# =====================================================
# MARK REPORT GENERATED
# =====================================================

async def mark_report_generated(
    db: AsyncSession,
    request_id,
    report_url: str,
    report_type: str,
    price: float,
):

    request = await get_verification_request(db, request_id)

    if not request:
        raise HTTPException(
            status_code=404,
            detail="Verification request not found",
        )

    request.report_generated = True
    request.report_pdf_url = report_url
    request.report_type = report_type
    request.report_price = price

    request.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(request)

    return request