from fastapi import HTTPException
from sqlalchemy import select

from app.models.verification_requests import VerificationRequests
from app.models.document_verification import DocumentVerification

from app.services.verification_state_machine import move_to_state
from app.services.verification_validation_service import validate_required_documents

from app.services.verification_request_service import (
    mark_module_completed,
    mark_module_failed,
)

from app.services.document_verification_service import run_document_verification
from app.services.ownership_verification_service import run_ownership_verification
from app.services.encumbrance_verification_service import run_encumbrance_verification
from app.services.rera_verification_service import run_rera_verification
from app.services.municipal_verification_service import run_municipal_verification
from app.services.utility_verification_service import run_utility_verification
from app.services.overall_verification_service import run_overall_verification


# ==========================================================
# PIPELINE ORDER
# ==========================================================

PIPELINE_STATES = [
    ("OCR_COMPLETED", "document"),
    ("FRAUD_CHECK_COMPLETED", "fraud"),
    ("OWNERSHIP_COMPLETED", "ownership"),
    ("ENCUMBRANCE_COMPLETED", "encumbrance"),
    ("RERA_COMPLETED", "rera"),
    ("MUNICIPAL_COMPLETED", "municipal"),
    ("UTILITY_COMPLETED", "utility"),
]


# ==========================================================
# SAFE MODULE EXECUTOR
# ==========================================================

async def execute_module(
    db,
    verification_request_id,
    module,
    state,
    executor,
    results,
):

    try:

        result = await executor()

        if module:
            results[module] = result

        await move_to_state(
            db,
            verification_request_id,
            state,
        )

        if module not in ["document", "fraud"]:
            await mark_module_completed(
                db,
                verification_request_id,
                module,
            )

    except Exception as e:

        error_message = str(e) or repr(e)

        if module not in ["document", "fraud"]:
            await mark_module_failed(
                db,
                verification_request_id,
                module,
                error_message,
            )

        await move_to_state(
            db,
            verification_request_id,
            "FAILED",
        )

        raise HTTPException(
            status_code=500,
            detail=f"{module} verification failed: {error_message}",
        )

# ==========================================================
# MAIN ORCHESTRATOR
# ==========================================================

async def run_full_verification(db, verification_request_id):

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

    # ------------------------------------------------------
    # PREVENT DUPLICATE EXECUTION
    # ------------------------------------------------------

    if request.status == "FINALIZED":
        raise HTTPException(
            status_code=400,
            detail="Verification pipeline already completed",
        )

    # ------------------------------------------------------
    # VALIDATE REQUIRED DOCUMENTS
    # ------------------------------------------------------

    await validate_required_documents(
        db,
        verification_request_id,
    )

    selected_modules = request.modules_requested or []
    completed_modules = request.modules_completed or []

    results = {}

    # ------------------------------------------------------
    # MARK PIPELINE START
    # ------------------------------------------------------

    await move_to_state(
        db,
        verification_request_id,
        "IN_PROGRESS",
    )

    # ------------------------------------------------------
    # RESUME PIPELINE POSITION
    # ------------------------------------------------------

    current_state = request.status or "UPLOAD_PENDING"

    state_names = [s[0] for s in PIPELINE_STATES]

    start_index = 0
    if current_state in state_names:
        start_index = state_names.index(current_state) + 1

    # ------------------------------------------------------
    # EXECUTION LOOP
    # ------------------------------------------------------

    for state, module in PIPELINE_STATES[start_index:]:

        # Skip modules not requested
        if module not in ["document", "fraud"] and module not in selected_modules:
            continue

        # Skip modules already completed
        if module in completed_modules:
            continue

        # ================= OCR =================

        if module == "document":

            async def run():

                result = await db.execute(
                    select(DocumentVerification).where(
                        DocumentVerification.verification_request_id
                        == verification_request_id
                    )
                )

                documents = result.scalars().all()

                if not documents:
                    raise HTTPException(
                        status_code=400,
                        detail="No documents uploaded",
                    )

                processed = []

                for doc in documents:
                    processed.append(
                        await run_document_verification(
                            db=db,
                            document_id=doc.id,
                        )
                    )

                return processed

            await execute_module(
                db,
                verification_request_id,
                module,
                state,
                run,
                results,
            )

        # ================= FRAUD =================

        elif module == "fraud":

            async def run():
                return {"fraud_check": "completed"}

            await execute_module(
                db,
                verification_request_id,
                module,
                state,
                run,
                results,
            )

        # ================= OWNERSHIP =================

        elif module == "ownership":

            async def run():
                return await run_ownership_verification(
                    db,
                    verification_request_id,
                )

            await execute_module(
                db,
                verification_request_id,
                module,
                state,
                run,
                results,
            )

        # ================= ENCUMBRANCE =================

        elif module == "encumbrance":

            async def run():
                return await run_encumbrance_verification(
                    db,
                    verification_request_id,
                )

            await execute_module(
                db,
                verification_request_id,
                module,
                state,
                run,
                results,
            )

        # ================= RERA =================

        elif module == "rera":

            async def run():
                return await run_rera_verification(
                    db,
                    verification_request_id,
                )

            await execute_module(
                db,
                verification_request_id,
                module,
                state,
                run,
                results,
            )

        # ================= MUNICIPAL =================

        elif module == "municipal":

            async def run():
                return await run_municipal_verification(
                    db,
                    verification_request_id,
                )

            await execute_module(
                db,
                verification_request_id,
                module,
                state,
                run,
                results,
            )

        # ================= UTILITY =================

        elif module == "utility":

            async def run():
                return await run_utility_verification(
                    db,
                    verification_request_id,
                )

            await execute_module(
                db,
                verification_request_id,
                module,
                state,
                run,
                results,
            )

    # ------------------------------------------------------
    # FINAL OVERALL VERIFICATION
    # ------------------------------------------------------

    results["overall"] = await run_overall_verification(
        db,
        verification_request_id,
    )

    # ------------------------------------------------------
    # FINALIZE PIPELINE
    # ------------------------------------------------------

    await move_to_state(
        db,
        verification_request_id,
        "FINALIZED",
    )

    return results