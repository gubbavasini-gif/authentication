from datetime import datetime
from app.models.verification_requests import VerificationRequests
from fastapi import HTTPException


# ==========================================================
# GLOBAL ORDER (MASTER ORDER)
# ==========================================================

MASTER_FLOW = [
    "UPLOAD_PENDING",
    "IN_PROGRESS",
    "OCR_COMPLETED",
    "FRAUD_CHECK_COMPLETED",
    "OWNERSHIP_COMPLETED",
    "ENCUMBRANCE_COMPLETED",
    "RERA_COMPLETED",
    "MUNICIPAL_COMPLETED",
    "UTILITY_COMPLETED",
    "FAILED",
    "FINALIZED",
]


# ==========================================================
# MODULE STATE MAP
# ==========================================================

MODULE_STATE_MAP = {
    "ownership": "OWNERSHIP_COMPLETED",
    "encumbrance": "ENCUMBRANCE_COMPLETED",
    "rera": "RERA_COMPLETED",
    "municipal": "MUNICIPAL_COMPLETED",
    "utility": "UTILITY_COMPLETED",
}


# ==========================================================
# BUILD DYNAMIC FLOW (FIXED ORDER)
# ==========================================================

def build_state_flow(request):
    """
    Build workflow respecting MASTER_FLOW order,
    not user module order.
    """

    requested = set(request.modules_requested or [])

    flow = [
        "UPLOAD_PENDING",
        "IN_PROGRESS",
        "OCR_COMPLETED",
        "FRAUD_CHECK_COMPLETED",
    ]

    for state in MASTER_FLOW:

        if state in [
            "UPLOAD_PENDING",
            "IN_PROGRESS",
            "OCR_COMPLETED",
            "FRAUD_CHECK_COMPLETED",
            "FAILED",
            "FINALIZED",
        ]:
            continue

        for module, mapped_state in MODULE_STATE_MAP.items():

            if mapped_state == state and module in requested:
                flow.append(state)

    flow.append("FINALIZED")

    return flow


# ==========================================================
# VALIDATE TRANSITION
# ==========================================================

def validate_transition(flow, current_state, next_state):

    # -----------------------------------------
    # allow failure from any state
    # -----------------------------------------
    if next_state == "FAILED":
        return

    # -----------------------------------------
    # allow retry after failure
    # -----------------------------------------
    if current_state == "FAILED":
        return

    # -----------------------------------------
    # allow idempotent transition
    # -----------------------------------------
    if current_state == next_state:
        return

    # -----------------------------------------
    # validate states exist in flow
    # -----------------------------------------
    if current_state not in flow:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid current state: {current_state}"
        )

    if next_state not in flow:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid next state: {next_state}"
        )

    current_index = flow.index(current_state)
    next_index = flow.index(next_state)

    # -----------------------------------------
    # prevent backward transitions
    # -----------------------------------------
    if next_index < current_index:
        raise HTTPException(
            status_code=400,
            detail=f"Backward transition not allowed {current_state} → {next_state}"
        )

    # -----------------------------------------
    # allow forward transitions (skip states if modules not requested)
    # -----------------------------------------
    return


# ==========================================================
# MOVE STATE
# ==========================================================

async def move_to_state(db, verification_request_id, next_state):

    request = await db.get(VerificationRequests, verification_request_id)

    if not request:
        raise HTTPException(
            status_code=404,
            detail="Verification request not found"
            )
    current_state = request.status or "UPLOAD_PENDING"

    flow = build_state_flow(request)

    validate_transition(flow, current_state, next_state)

    if current_state != next_state:

        request.status = next_state
        request.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(request)

    return request.status