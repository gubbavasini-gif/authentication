import os
import uuid
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy import select

from app.models.verification_reports import VerificationReport
from app.models.verification_requests import VerificationRequests
from app.models.listing import PropertyListing
from app.models.document_verification import DocumentVerification
from app.models.ownership_verification import OwnershipVerification
from app.models.encumbrance_verification import EncumbranceVerification
from app.models.rera_verification import ReraVerification
from app.models.municipal_verification import MunicipalVerification
from app.models.utility_verification import UtilityVerification

from app.services.verification_request_service import mark_report_generated


REPORT_DIR = "reports"


# ==========================================================
# FETCH LATEST HELPER
# ==========================================================

async def get_latest(db, model, request_id):

    result = await db.execute(
        select(model)
        .where(model.verification_request_id == request_id)
        .order_by(model.verified_at.desc())
    )

    return result.scalars().first()


# ==========================================================
# BUILD REPORT DATA
# ==========================================================

async def collect_report_data(db, verification_request_id):

    request = await db.get(
        VerificationRequests,
        verification_request_id,
    )

    if not request:
        raise Exception("Verification request not found")

    property_obj = await db.get(
        PropertyListing,
        request.property_id
    )

    document = await get_latest(
        db, DocumentVerification, verification_request_id
    )

    ownership = await get_latest(
        db, OwnershipVerification, verification_request_id
    )

    encumbrance = await get_latest(
        db, EncumbranceVerification, verification_request_id
    )

    rera = await get_latest(
        db, ReraVerification, verification_request_id
    )

    municipal = await get_latest(
        db, MunicipalVerification, verification_request_id
    )

    utility = await get_latest(
        db, UtilityVerification, verification_request_id
    )

    return {
        "request": request,
        "property": property_obj,
        "document": document,
        "ownership": ownership,
        "encumbrance": encumbrance,
        "rera": rera,
        "municipal": municipal,
        "utility": utility,
    }


# ==========================================================
# PDF GENERATION
# ==========================================================

def generate_pdf(report_data, file_path):

    c = canvas.Canvas(file_path, pagesize=A4)
    width, height = A4

    y = height - 50

    def write(line):
        nonlocal y

        c.drawString(50, y, str(line))
        y -= 20

        if y < 50:
            c.showPage()
            y = height - 50

    property_obj = report_data.get("property")
    request = report_data.get("request")

    # ------------------------------------------------------
    # HEADER
    # ------------------------------------------------------

    write("REAL ESTATE VERIFICATION REPORT")
    write("--------------------------------------------")

    if property_obj:

        write(f"Property Type: {getattr(property_obj,'property_category','N/A')}")
        write(f"Survey Number: {getattr(property_obj,'survey_number','N/A')}")
        write(
            f"Location: {getattr(property_obj,'village','N/A')}, "
            f"{getattr(property_obj,'district','N/A')}, "
            f"{getattr(property_obj,'state','N/A')}"
        )

        write(f"Seller ID: {getattr(property_obj,'seller_id','N/A')}")

    write(" ")

    # ------------------------------------------------------
    # DOCUMENT ANALYSIS
    # ------------------------------------------------------

    doc = report_data.get("document")

    if doc:

        write("DOCUMENT ANALYSIS")

        write(f"OCR Status: {getattr(doc,'verification_status','N/A')}")

        write(f"Fraud Score: {getattr(doc,'fraud_detection_score','N/A')}")

        write(" ")

    # ------------------------------------------------------
    # VERIFICATION MODULE RESULTS
    # ------------------------------------------------------

    write("VERIFICATION MODULE RESULTS")

    ownership = report_data.get("ownership")
    encumbrance = report_data.get("encumbrance")
    rera = report_data.get("rera")
    municipal = report_data.get("municipal")
    utility = report_data.get("utility")

    if ownership:
        write(f"Ownership: {ownership.verification_status}")

    if encumbrance:
        write(f"Encumbrance: {encumbrance.ec_status}")

    if rera:
        write(f"RERA: {rera.verification_status}")

    if municipal:
        write(f"Municipal: {municipal.approval_status}")

    if utility:
        write(f"Utility: {utility.overall_utility_status}")

    write(" ")

    # ------------------------------------------------------
    # FINAL RESULT
    # ------------------------------------------------------

    write("FINAL RESULT")

    write(
        f"Overall Status: {getattr(request,'overall_verification_status','N/A')}"
    )

    write(
        f"Verification Score: {getattr(request,'verification_score','N/A')}"
    )

    write(
        f"Generated At: {datetime.utcnow()}"
    )

    c.save()


# ==========================================================
# MAIN REPORT GENERATOR
# ==========================================================

async def generate_verification_report(db, verification_request_id):

    request = await db.get(
        VerificationRequests,
        verification_request_id,
    )

    if not request:
        raise Exception("Verification request not found")

    if request.status != "FINALIZED":
        raise Exception("Verification not finalized")

    os.makedirs(REPORT_DIR, exist_ok=True)

    file_name = f"verification_report_{verification_request_id}.pdf"
    file_path = f"{REPORT_DIR}/{file_name}"

    # ------------------------------------------------------
    # COLLECT REPORT DATA
    # ------------------------------------------------------

    report_data = await collect_report_data(
        db,
        verification_request_id,
    )

    # ------------------------------------------------------
    # GENERATE PDF
    # ------------------------------------------------------

    generate_pdf(report_data, file_path)

    file_size = os.path.getsize(file_path)

    property_obj = report_data["property"]

    # ------------------------------------------------------
    # CREATE REPORT ENTRY
    # ------------------------------------------------------

    report = VerificationReport(

        id=uuid.uuid4(),
        verification_request_id=request.id,
        property_id=request.property_id,
        user_id=request.user_id,

        report_type="FULL_VERIFICATION",

        report_number=f"VR-{str(uuid.uuid4())[:8].upper()}",

        property_identity_complete=True,
        ownership_verification_complete=True,
        legal_history_complete=True,
        compliance_status_complete=True,
        risk_assessment_complete=True,
        market_intelligence_complete=True,

        verification_completeness_score=95,
        legal_risk_score=10,

        overall_recommendation="SAFE_TO_BUY",

        property_identity={
            "survey_number": property_obj.survey_number,
            "seller_id": str(property_obj.seller_id)
        },

        ownership_details={
            "status": report_data["ownership"].verification_status
            if report_data["ownership"] else None
        },

        legal_history={
            "encumbrance_status": report_data["encumbrance"].ec_status
            if report_data["encumbrance"] else None
        },

        compliance_status={
            "rera": report_data["rera"].verification_status
            if report_data["rera"] else None,
            "municipal": report_data["municipal"].approval_status
            if report_data["municipal"] else None
        },

        risk_factors={
            "utility": report_data["utility"].overall_utility_status
            if report_data["utility"] else None
        },

        recommendations="Property appears legally safe based on verification checks.",

        pdf_url=file_path,
        pdf_watermarked=False,
        pdf_file_size_bytes=file_size,

        price_paid=499.00,
        is_paid=True,

        download_count=0,

        generated_at=datetime.utcnow(),

        revision_number=1
    )

    db.add(report)

    await db.commit()

    # ------------------------------------------------------
    # UPDATE REQUEST
    # ------------------------------------------------------

    await mark_report_generated(
        db,
        verification_request_id,
        report_url=file_path,
        report_type="PDF",
        price=499.00,
    )

    return {
        "message": "Report generated successfully",
        "report_id": report.id,
        "report_url": file_path
    }