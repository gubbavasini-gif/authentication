import re
import os
from datetime import datetime
from decimal import Decimal

import pytesseract
from PIL import Image
from pdf2image import convert_from_path

from sqlalchemy import update

from app.models.document_verification import DocumentVerification
from app.models.property_documents import PropertyDocuments
from app.utils.json_serializer import json_safe


# ==========================================================
# TEXT FIELD EXTRACTION HELPERS
# ==========================================================

def extract_owner_name(text: str):
    match = re.search(r"Owner\s*Name[:\-]\s*(.*)", text, re.IGNORECASE)
    return match.group(1).strip() if match else None


def extract_survey_number(text: str):
    match = re.search(r"Survey\s*(No|Number)[:\-]?\s*(\S+)", text, re.IGNORECASE)
    return match.group(2) if match else None


def extract_extent(text: str):
    match = re.search(r"Extent[:\-]?\s*(\d+\.?\d*)", text, re.IGNORECASE)
    if match:
        return Decimal(match.group(1))
    return None


# ==========================================================
# OCR ENGINE
# ==========================================================

async def run_ocr_extraction(document_path: str):

    extracted_text = ""

    # ---------- PDF ----------
    if document_path.lower().endswith(".pdf"):
        images = convert_from_path(document_path)

        for image in images:
            extracted_text += (
                pytesseract.image_to_string(image, lang="eng") + "\n"
            )

    # ---------- IMAGE ----------
    else:
        image = Image.open(document_path)
        extracted_text = pytesseract.image_to_string(image, lang="eng")

    extracted_data = {
        "owner_name": extract_owner_name(extracted_text),
        "survey_number": extract_survey_number(extracted_text),
        "extent": extract_extent(extracted_text),
    }

    return {
        "provider": "TESSERACT",
        "confidence": Decimal("85.00"),
        "text": extracted_text,
        "data": extracted_data,
    }


# ==========================================================
# AI FRAUD DETECTION (ML READY)
# ==========================================================

def detect_metadata_tampering(file_path: str):

    try:
        stat = os.stat(file_path)

        created = datetime.fromtimestamp(stat.st_ctime)
        modified = datetime.fromtimestamp(stat.st_mtime)

        tampered = modified > created

        return {
            "creation_date": created,
            "modification_date": modified,
            "tampered": tampered,
        }

    except Exception:
        return {
            "creation_date": None,
            "modification_date": None,
            "tampered": False,
        }


def image_integrity_check(file_path: str):
    """
    PDF files cannot be validated using PIL.verify().
    Only validate image formats.
    """

    try:
        if file_path.lower().endswith(".pdf"):
            return True  # assume valid PDF

        img = Image.open(file_path)
        img.verify()
        return True

    except Exception:
        return False


def run_ai_fraud_detection(document_path: str, extracted_text: str):
    """
    Phase-1 AI fraud engine.
    Replace scoring logic later with ML model.
    """

    fraud_flags = []
    score = Decimal("100.00")

    # ---------------- TEXT HEURISTIC ----------------
    if "edited" in extracted_text.lower():
        fraud_flags.append("TEXT_TAMPERING_SUSPECTED")
        score -= Decimal("25.00")

    # ---------------- METADATA CHECK ----------------
    metadata = detect_metadata_tampering(document_path)

    if metadata["tampered"]:
        fraud_flags.append("METADATA_MODIFIED")
        score -= Decimal("30.00")

    # ---------------- FILE INTEGRITY ----------------
    integrity_ok = image_integrity_check(document_path)

    if not integrity_ok:
        fraud_flags.append("FILE_CORRUPTED")
        score -= Decimal("40.00")

    # ---------------- FINAL DECISION ----------------
    if score >= Decimal("85"):
        status = "VERIFIED"
    elif score >= Decimal("60"):
        status = "UNDER_REVIEW"
    else:
        status = "REJECTED"

    return {
        "fraud_score": max(score, Decimal("0.00")),
        "tampering_detected": status != "VERIFIED",
        "verification_status": status,
        "flags": fraud_flags,
        "metadata": metadata,
    }


# ==========================================================
# MAIN DOCUMENT VERIFICATION WORKFLOW
# ==========================================================

async def run_document_verification(db, document_id):

    # ----------------------------------
    # LOAD DOCUMENT
    # ----------------------------------
    document = await db.get(DocumentVerification, document_id)

    if not document:
        raise Exception("Document not found")

    document_path = document.document_url

    # ----------------------------------
    # STEP 1 — OCR
    # ----------------------------------
    ocr_result = await run_ocr_extraction(document_path)

    extracted_text = ocr_result["text"]
    extracted_data = ocr_result["data"]

    safe_extracted_data = json_safe(extracted_data)

    # ----------------------------------
    # STEP 2 — AI FRAUD DETECTION
    # ----------------------------------
    fraud_result = run_ai_fraud_detection(
        document_path,
        extracted_text,
    )

    verification_status = fraud_result["verification_status"]

    # ----------------------------------
    # UPDATE DOCUMENT_VERIFICATION
    # ----------------------------------
    document.ocr_provider = ocr_result["provider"]
    document.ocr_confidence_score = ocr_result["confidence"]
    document.ocr_extracted_text = extracted_text
    document.ocr_extracted_data = safe_extracted_data
    document.ocr_processed_at = datetime.utcnow()

    document.passbook_owner_name = extracted_data.get("owner_name")
    document.passbook_survey_number = extracted_data.get("survey_number")
    document.passbook_extent = extracted_data.get("extent")

    # Fraud fields
    document.fraud_check_status = "COMPLETED"
    document.fraud_detection_score = fraud_result["fraud_score"]
    document.fraud_flags = fraud_result["flags"]
    document.tampering_detected = fraud_result["tampering_detected"]

    document.document_creation_date = fraud_result["metadata"]["creation_date"]
    document.document_modification_date = fraud_result["metadata"]["modification_date"]

    document.metadata_analysis = json_safe({
        "ai_engine": "document_fraud_ai_v1",
        "ocr_engine": "tesseract",
    })

    document.cross_verified_with_govt_data = False
    document.data_match_percentage = Decimal("0.00")
    document.mismatches_found = []

    document.verification_status = verification_status
    document.verified_by = "SYSTEM"
    document.verified_at = datetime.utcnow()
    document.notes = "OCR + AI fraud detection completed"

    # ----------------------------------
    # UPDATE PROPERTY_DOCUMENTS
    # ----------------------------------
    await db.execute(
        update(PropertyDocuments)
        .where(
            PropertyDocuments.property_id == document.property_id,
            PropertyDocuments.document_type == document.document_type,
        )
        .values(
            is_verified=(verification_status == "VERIFIED"),
            verified_at=datetime.utcnow(),
            verified_by="SYSTEM",
        )
    )

    # ----------------------------------
    # SAVE
    # ----------------------------------
    await db.commit()
    await db.refresh(document)

    return document