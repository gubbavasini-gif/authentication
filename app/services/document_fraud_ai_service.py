# app/services/document_fraud_ai_service.py

from decimal import Decimal
from datetime import datetime
import os


# ==========================================================
# FEATURE EXTRACTION
# ==========================================================

def extract_document_features(document_path, extracted_text):

    stat = os.stat(document_path)

    created_time = datetime.fromtimestamp(stat.st_ctime)
    modified_time = datetime.fromtimestamp(stat.st_mtime)

    features = {
        "text_length": len(extracted_text),
        "modified_after_creation": modified_time > created_time,
        "contains_edit_word": "edited" in extracted_text.lower(),
    }

    return features, created_time, modified_time


# ==========================================================
# AI FRAUD PREDICTION (PHASE-1 ML SIMULATION)
# ==========================================================

def predict_fraud(features):

    score = Decimal("95.00")
    flags = []

    if features["modified_after_creation"]:
        score -= Decimal("25.00")
        flags.append("FILE_METADATA_MODIFIED")

    if features["contains_edit_word"]:
        score -= Decimal("35.00")
        flags.append("TEXT_EDIT_DETECTED")

    if features["text_length"] < 50:
        score -= Decimal("20.00")
        flags.append("LOW_TEXT_CONTENT")

    tampered = score < Decimal("70.00")
    return {
        "fraud_score": max(score, Decimal("0.00")),
        "tampering_detected": tampered,
        "flags": flags,
    }