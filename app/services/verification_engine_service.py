from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.verification_requests import VerificationRequests


# =====================================================
# START VERIFICATION WORKFLOW
# =====================================================

async def start_verification_engine(db: AsyncSession, request_id):

    result = await db.execute(
        select(VerificationRequests).where(
            VerificationRequests.id == request_id
        )
    )

    request = result.scalars().first()

    if not request:
        return None

    request.status = "PROCESSING"
    request.started_at = datetime.utcnow()

    await db.commit()

    # Run modules
    await run_verification_modules(db, request)

    return request

async def run_verification_modules(db, request):

    completed = []
    failed = []

    for module in request.modules_requested or []:

        success = await execute_module(module, request)

        if success:
            completed.append(module)
        else:
            failed.append(module)

    request.modules_completed = completed
    request.modules_failed = failed

    # Determine final status
    await finalize_verification(request)

    await db.commit()

async def execute_module(module_name: str, request):

    # Later replace with real APIs

    simulated_success_modules = [
        "OWNERSHIP_VERIFICATION",
        "RERA_VERIFICATION",
        "MUNICIPAL_APPROVAL"
    ]

    return module_name in simulated_success_modules

async def finalize_verification(request):

    total = len(request.modules_requested or [])
    success = len(request.modules_completed or [])

    if success == total:
        request.overall_verification_status = "FULLY_VERIFIED"
        request.verification_score = 100
        request.risk_level = "LOW"

    elif success >= total / 2:
        request.overall_verification_status = "PARTIALLY_VERIFIED"
        request.verification_score = 60
        request.risk_level = "MEDIUM"

    else:
        request.overall_verification_status = "VERIFICATION_FAILED"
        request.verification_score = 30
        request.risk_level = "HIGH"

    request.status = "COMPLETED"
    request.completed_at = datetime.utcnow()

    request.processing_time_seconds = int(
        (request.completed_at - request.started_at).total_seconds()
    )
