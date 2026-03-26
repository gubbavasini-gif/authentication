from datetime import datetime
from sqlalchemy import select

from app.models.verification_requests import VerificationRequests
from app.models.ownership_verification import OwnershipVerification
from app.models.encumbrance_verification import EncumbranceVerification
from app.models.rera_verification import ReraVerification
from app.models.municipal_verification import MunicipalVerification
from app.models.utility_verification import UtilityVerification


# ==========================================================
# STATUS → SCORE CONVERTER
# ==========================================================

def score_ownership(status):
    return {
        "FULLY_VERIFIED": 100,
        "PARTIALLY_VERIFIED": 70,
        "UNDER_REVIEW": 40,
        "VERIFICATION_FAILED": 0,
    }.get(status, 50)


def score_encumbrance(status):
    return {
        "CLEAR_TITLE": 100,
        "UNDER_REVIEW": 50,
        "ENCUMBERED": 0,
    }.get(status, 50)


def score_rera(status):
    return {
        "FULLY_VERIFIED": 100,
        "PARTIALLY_VERIFIED": 70,
        "VERIFICATION_FAILED": 20,
    }.get(status, 50)


def score_municipal(status):
    return {
        "APPROVED": 100,
        "UNDER_REVIEW": 50,
        "UNAPPROVED": 0,
    }.get(status, 50)


def score_utility(status):
    return {
        "ACTIVE_CONNECTION": 100,
        "DUES_PENDING": 60,
        "NO_CONNECTION": 20,
    }.get(status, 50)


# ==========================================================
# FETCH LATEST RECORD
# ==========================================================

async def get_latest(db, model, verification_request_id):

    result = await db.execute(
        select(model)
        .where(model.verification_request_id == verification_request_id)
        .order_by(model.verified_at.desc())
    )

    return result.scalars().first()


# ==========================================================
# FINAL STATUS + RISK LEVEL
# ==========================================================

def determine_overall_status(score):

    if score >= 85:
        return "FULLY_VERIFIED", "LOW"

    if score >= 60:
        return "PARTIALLY_VERIFIED", "MEDIUM"

    if score >= 40:
        return "UNDER_REVIEW", "HIGH"

    return "VERIFICATION_FAILED", "CRITICAL"


# ==========================================================
# MAIN ENGINE
# ==========================================================

async def run_overall_verification(db, verification_request_id):

    request = await db.get(VerificationRequests, verification_request_id)

    if not request:
        raise Exception("Verification request not found")

    selected_modules = request.modules_requested or []

    scores = []
    module_scores = {}

    # ---------------- OWNERSHIP ----------------
    if "ownership" in selected_modules:
        ownership = await get_latest(
            db, OwnershipVerification, verification_request_id
        )
        if ownership:
            score = score_ownership(ownership.verification_status)
            scores.append(score)
            module_scores["ownership"] = score

    # ---------------- ENCUMBRANCE ----------------
    if "encumbrance" in selected_modules:
        encumbrance = await get_latest(
            db, EncumbranceVerification, verification_request_id
        )
        if encumbrance:
            score = score_encumbrance(encumbrance.ec_status)
            scores.append(score)
            module_scores["encumbrance"] = score

    # ---------------- RERA ----------------
    if "rera" in selected_modules:
        rera = await get_latest(
            db, ReraVerification, verification_request_id
        )
        if rera:
            score = score_rera(rera.verification_status)
            scores.append(score)
            module_scores["rera"] = score

    # ---------------- MUNICIPAL ----------------
    if "municipal" in selected_modules:
        municipal = await get_latest(
            db, MunicipalVerification, verification_request_id
        )
        if municipal:
            score = score_municipal(municipal.approval_status)
            scores.append(score)
            module_scores["municipal"] = score

    # ---------------- UTILITY ----------------
    if "utility" in selected_modules:
        utility = await get_latest(
            db, UtilityVerification, verification_request_id
        )
        if utility:
            score = score_utility(utility.overall_utility_status)
            scores.append(score)
            module_scores["utility"] = score

    if not scores:
        raise Exception("No verification modules completed")

    overall_score = round(sum(scores) / len(scores), 2)

    overall_status, risk_level = determine_overall_status(overall_score)

    # ------------------------------------------------------
    # UPDATE REQUEST
    # ------------------------------------------------------

    request.overall_verification_status = overall_status
    request.verification_score = overall_score
    request.risk_level = risk_level
    request.completed_at = datetime.utcnow()

    await db.commit()
    await db.refresh(request)

    return {
        "overall_status": overall_status,
        "risk_level": risk_level,
        "verification_score": overall_score,
        "module_scores": module_scores,
    }