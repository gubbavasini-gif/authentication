from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Query
from sqlalchemy.orm import Session
from datetime import datetime, date
import uuid
import logging
import os
from sqlalchemy.ext.asyncio import AsyncSession
import re
from sqlalchemy import select
from pathlib import Path
from typing import List, Optional, Dict
from fastapi import Depends, HTTPException, status
from app.core.database import get_db
from app.models.users import User, UserType
from app.models.kyc import KYCVerification, ProfessionalKYC, KYCDocument, VerificationStatus, KYCLevel
from app.services.kyc_service import KYCService
from app.services.email_service import EmailService
from app.utils.security import get_current_user
from app.schemas.kyc import (
    AadhaarVerificationRequest, PANVerificationRequest,
    RERAVerificationRequest, GSTVerificationRequest, CompanyRegistrationRequest,
    KYCStatusResponse, KYCVerificationResponse
)

router = APIRouter()
logger = logging.getLogger(__name__)

email_service = EmailService()

def require_roles(allowed_roles: List[str]):
    def role_checker(current_user: User = Depends(get_current_user)):
        if current_user.user_type not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Allowed roles: {', '.join(allowed_roles)}"
            )
        return current_user
    return role_checker


async def save_kyc_document(user_id: str, document_type: str, file: UploadFile) -> str:

    if not file or not file.filename:
        raise HTTPException(status_code=400, detail="Invalid file")

    allowed_types = ["image/jpeg", "image/png", "image/jpg", "application/pdf"]
    max_size = 10 * 1024 * 1024

    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Invalid file type")

    contents = await file.read()

    if not contents:
        raise HTTPException(status_code=400, detail="Empty file")

    if len(contents) > max_size:
        raise HTTPException(status_code=400, detail="File too large")

    file_extension = file.filename.split('.')[-1] if '.' in file.filename else "jpg"

    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
    unique_id = uuid.uuid4().hex[:8]

    filename = f"{user_id}_{document_type}_{timestamp}_{unique_id}.{file_extension}"

    # Absolute safe base path
    base_dir = Path.cwd()
    uploads_root = base_dir / "uploads"
    kyc_root = uploads_root / "kyc_documents"
    user_dir = kyc_root / user_id
    upload_dir = user_dir / document_type

    try:
        # Create step-by-step (more reliable on Windows)
        os.makedirs(uploads_root, exist_ok=True)
        os.makedirs(kyc_root, exist_ok=True)
        os.makedirs(user_dir, exist_ok=True)
        os.makedirs(upload_dir, exist_ok=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Directory creation failed: {str(e)}")

    file_path = upload_dir / filename

    try:
        with open(file_path, "wb") as f:
            f.write(contents)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"File write failed: {str(e)}")

    return f"/uploads/kyc_documents/{user_id}/{document_type}/{filename}"


def mask_aadhaar(number: str) -> str:
    return "XXXX-XXXX-" + number[-4:] if number else None


def mask_pan(number: str) -> str:
    return "XXXXX" + number[-4:] if number else None


# ========== BASIC KYC ENDPOINTS (For ALL Users) ==========

@router.post("/basic/aadhaar", dependencies=[Depends(require_roles(["buyer", "seller", "agent", "builder"]))])
async def upload_aadhaar(
    aadhaar_number: str = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    is_valid, message = KYCService.validate_aadhaar(aadhaar_number)
    if not is_valid:
        raise HTTPException(status_code=400, detail=message)

    document_url = await save_kyc_document(str(current_user.id), "aadhaar", file)

    result = await db.execute(select(KYCVerification).where(KYCVerification.user_id == current_user.id))
    kyc = result.scalars().first()

    if not kyc:
        kyc = KYCVerification(
            id=uuid.uuid4(),
            user_id=current_user.id,
            kyc_level=KYCLevel.BASIC.value,
            verification_status=VerificationStatus.NOT_STARTED.value
        )
        db.add(kyc)
        await db.flush()

    kyc.aadhaar_number = aadhaar_number
    kyc.aadhaar_document_url = document_url
    kyc.aadhaar_verified = True
    kyc.aadhaar_verified_at = datetime.utcnow()

    await file.seek(0)
    contents = await file.read()

    document = KYCDocument(
        id=uuid.uuid4(),
        kyc_id=kyc.id,
        user_id=current_user.id,
        document_type="aadhaar",
        document_url=document_url,
        file_name=file.filename,
        file_size_bytes=len(contents),
        mime_type=file.content_type,
        document_metadata={
            "last4": aadhaar_number[-4:]
        }
    )

    db.add(document)
    await db.commit()

    # Send email
    await email_service.send_document_uploaded_email(
        to_email=current_user.email,
        user_name=current_user.full_name or "User",
        document_name="Aadhaar Card"
    )

    return {
        "success": True,
        "message": "Aadhaar card uploaded and verified successfully",
        "document": {
            "type": "aadhaar",
            "number": mask_aadhaar(aadhaar_number),
            "url": document_url,
            "verified": True,
            "verified_at": kyc.aadhaar_verified_at
        },
        "basic_verification": {
            "aadhaar_verified": True,
            "pan_verified": kyc.pan_verified
        },
        "next_step": "Upload PAN Card" if not kyc.pan_verified else "Complete"
    }


@router.post(
    "/basic/pan",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_roles(["buyer", "seller", "agent", "builder"]))]
)
async def upload_pan(
    pan_number: str = Form(..., description="10-digit PAN number"),
    file: UploadFile = File(..., description="PAN card image/PDF"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload and verify PAN card
    Required for ALL users
    """

    is_valid, message = KYCService.validate_pan(pan_number)

    if not is_valid:
        raise HTTPException(status_code=400, detail=message)

    pan_number = pan_number.upper()

    document_url = await save_kyc_document(str(current_user.id), "pan", file)

    if not document_url:
        raise HTTPException(status_code=500, detail="Failed to save document")

    result = await db.execute(
        select(KYCVerification).where(KYCVerification.user_id == current_user.id)
    )

    kyc = result.scalars().first()

    if not kyc:
        kyc = KYCVerification(
            id=uuid.uuid4(),
            user_id=current_user.id,
            kyc_level=KYCLevel.BASIC.value,
            verification_status=VerificationStatus.NOT_STARTED.value
        )

        db.add(kyc)
        await db.flush()

    # Update KYC
    kyc.pan_number = pan_number
    kyc.pan_document_url = document_url
    kyc.pan_verified = True
    kyc.pan_verified_at = datetime.utcnow()

    # Create document
    await file.seek(0)
    contents = await file.read()
    file_size = len(contents)

    document = KYCDocument(
        id=uuid.uuid4(),
        kyc_id=kyc.id,
        user_id=current_user.id,
        document_type="pan",
        document_url=document_url,
        file_name=file.filename,
        file_size_bytes=len(contents),
        mime_type=file.content_type or "application/octet-stream",
        document_metadata={
            "document_number": pan_number[-4:],
            "uploaded_at": datetime.utcnow().isoformat()
        }
    )

    db.add(document)

    await db.commit()

    await email_service.send_document_uploaded_email(
        to_email=current_user.email,
        user_name=current_user.full_name or "User",
        document_name="PAN Card"
    )

    basic_complete = kyc.aadhaar_verified and kyc.pan_verified

    next_step = "Submit for verification"

    if basic_complete:
        if current_user.user_type in ["agent", "builder"]:
            next_step = "Upload professional documents (RERA, GST)"

    return {
        "success": True,
        "message": "PAN card uploaded and verified successfully",
        "document": {
            "type": "pan",
            "number": mask_pan(pan_number),
            "url": document_url,
            "verified": True,
            "verified_at": kyc.pan_verified_at
        },
        "basic_verification": {
            "aadhaar_verified": kyc.aadhaar_verified,
            "pan_verified": True,
            "basic_complete": basic_complete
        },
        "next_step": next_step
    }

# ========== PROFESSIONAL KYC ENDPOINTS (For Agents/Builder ONLY) ==========

@router.post(
    "/professional/rera",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_roles(["agent", "builder"]))]
)
async def upload_rera(
    rera_license_number: str = Form(...),
    rera_state: str = Form(...),
    rera_expiry_date: Optional[str] = Form(None),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):

    if current_user.user_type not in [UserType.AGENT.value, UserType.BUILDER.value]:
        raise HTTPException(
            status_code=403,
            detail="Professional documents can only be uploaded by Agents and Builders"
        )

    if rera_expiry_date:
        try:
            datetime.strptime(rera_expiry_date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Invalid expiry_date format. Use YYYY-MM-DD"
            )

    result = await db.execute(
        select(KYCVerification).where(KYCVerification.user_id == current_user.id)
    )
    kyc = result.scalars().first()

    if not kyc:
        kyc = KYCVerification(
            id=uuid.uuid4(),
            user_id=current_user.id,
            kyc_level=KYCLevel.BASIC.value,
            verification_status=VerificationStatus.NOT_STARTED.value
        )
        db.add(kyc)
        await db.flush()

    result = await db.execute(
        select(ProfessionalKYC).where(ProfessionalKYC.kyc_id == kyc.id)
    )
    professional_kyc = result.scalars().first()

    if not professional_kyc:
        professional_kyc = ProfessionalKYC(
            id=uuid.uuid4(),
            kyc_id=kyc.id,
            user_id=current_user.id,
            verification_status=VerificationStatus.NOT_STARTED.value
        )
        db.add(professional_kyc)
        await db.flush()

    document_url = await save_kyc_document(str(current_user.id), "rera", file)

    if not document_url:
        raise HTTPException(status_code=500, detail="Failed to save document")

    professional_kyc.rera_license_number = rera_license_number
    professional_kyc.rera_state = rera_state.upper()

    if rera_expiry_date:
        professional_kyc.rera_expiry_date = datetime.strptime(
            rera_expiry_date, "%Y-%m-%d"
        ).date()

    professional_kyc.rera_document_url = document_url
    professional_kyc.rera_verified = True
    professional_kyc.rera_verified_at = datetime.utcnow()

    await file.seek(0)
    contents = await file.read()
    file_size = len(contents)

    document = KYCDocument(
        id=uuid.uuid4(),
        kyc_id=kyc.id,
        user_id=current_user.id,
        document_type="rera",
        document_url=document_url,
        file_name=file.filename,
        file_size_bytes=len(contents),
        mime_type=file.content_type or "application/octet-stream",
        document_metadata={
            "license_number": rera_license_number,
            "state": rera_state.upper(),
            "expiry_date": rera_expiry_date,
            "uploaded_at": datetime.utcnow().isoformat()
        }
    )

    db.add(document)

    await db.commit()

    await email_service.send_document_uploaded_email(
        to_email=current_user.email,
        user_name=current_user.full_name or "User",
        document_name="RERA License"
    )

    return {
        "success": True,
        "message": "RERA license uploaded successfully",
        "document": {
            "type": "rera",
            "license_number": rera_license_number,
            "state": rera_state.upper(),
            "expiry_date": rera_expiry_date,
            "url": document_url,
            "verified": True,
            "verified_at": professional_kyc.rera_verified_at
        },
        "professional_verification": {
            "rera_verified": True,
            "gst_verified": professional_kyc.gst_verified,
            "company_reg_verified": professional_kyc.company_reg_verified
            if current_user.user_type == "builder"
            else False
        },
        "next_step": "Upload GST Certificate"
        if not professional_kyc.gst_verified
        else "Complete"
    }
@router.post(
    "/professional/gst",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_roles(["agent", "builder"]))]
)
async def upload_gst(
    gst_number: str = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):

    if current_user.user_type not in [UserType.AGENT.value, UserType.BUILDER.value]:
        raise HTTPException(
            status_code=403,
            detail="Professional documents can only be uploaded by Agents and Builders"
        )

    is_valid, message = KYCService.validate_gst(gst_number)

    if not is_valid:
        raise HTTPException(status_code=400, detail=message)

    result = await db.execute(
        select(KYCVerification).where(KYCVerification.user_id == current_user.id)
    )
    kyc = result.scalars().first()

    if not kyc:
        raise HTTPException(
            status_code=404,
            detail="Please complete basic KYC first"
        )

    result = await db.execute(
        select(ProfessionalKYC).where(ProfessionalKYC.kyc_id == kyc.id)
    )
    professional_kyc = result.scalars().first()

    if not professional_kyc:
        professional_kyc = ProfessionalKYC(
            id=uuid.uuid4(),
            kyc_id=kyc.id,
            user_id=current_user.id,
            verification_status=VerificationStatus.NOT_STARTED.value
        )
        db.add(professional_kyc)
        await db.flush()

    document_url = await save_kyc_document(str(current_user.id), "gst", file)

    if not document_url:
        raise HTTPException(status_code=500, detail="Failed to save document")

    professional_kyc.gst_number = gst_number.upper()
    professional_kyc.gst_document_url = document_url
    professional_kyc.gst_verified = True
    professional_kyc.gst_verified_at = datetime.utcnow()

    await file.seek(0)
    contents = await file.read()
    file_size = len(contents)

    document = KYCDocument(
        id=uuid.uuid4(),
        kyc_id=kyc.id,
        user_id=current_user.id,
        document_type="gst",
        document_url=document_url,
        file_name=file.filename,
        file_size_bytes=len(contents),
        mime_type=file.content_type or "application/octet-stream",
        document_metadata={
            "gst_number": gst_number[-4:],
            "uploaded_at": datetime.utcnow().isoformat()
        }
    )

    db.add(document)

    await db.commit()

    await email_service.send_document_uploaded_email(
        to_email=current_user.email,
        user_name=current_user.full_name or "User",
        document_name="GST Certificate"
    )

    next_step = "Complete"

    if current_user.user_type == "builder" and not professional_kyc.company_reg_verified:
        next_step = "Upload Company Registration"

    return {
        "success": True,
        "message": "GST certificate uploaded successfully",
        "document": {
            "type": "gst",
            "gst_number": gst_number[-4:],
            "url": document_url,
            "verified": True,
            "verified_at": professional_kyc.gst_verified_at
        },
        "professional_verification": {
            "rera_verified": professional_kyc.rera_verified,
            "gst_verified": True,
            "company_reg_verified": professional_kyc.company_reg_verified
            if current_user.user_type == "builder"
            else False
        },
        "next_step": next_step
    }



@router.post("/professional/company", dependencies=[Depends(require_roles(["builder"]))])
async def upload_company(
    company_registration_number: str = Form(...),
    company_name: str = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(KYCVerification).where(KYCVerification.user_id == current_user.id))
    kyc = result.scalars().first()

    if not kyc:
        raise HTTPException(status_code=400, detail="Complete basic KYC first")

    result = await db.execute(select(ProfessionalKYC).where(ProfessionalKYC.kyc_id == kyc.id))
    professional = result.scalars().first()

    if not professional:
        professional = ProfessionalKYC(
            id=uuid.uuid4(),
            kyc_id=kyc.id,
            user_id=current_user.id,
            verification_status=VerificationStatus.NOT_STARTED.value
        )
        db.add(professional)
        await db.flush()

    document_url = await save_kyc_document(str(current_user.id), "company_reg", file)

    professional.company_registration_number = company_registration_number
    professional.company_name = company_name
    professional.company_reg_document_url = document_url
    professional.company_reg_verified = True
    professional.company_reg_verified_at = datetime.utcnow()

    await file.seek(0)
    contents = await file.read()

    document = KYCDocument(
        id=uuid.uuid4(),
        kyc_id=kyc.id,
        user_id=current_user.id,
        document_type="company_reg",
        document_url=document_url,
        file_name=file.filename,
        file_size_bytes=len(contents),
        mime_type=file.content_type,
        document_metadata={
            "registration_number": company_registration_number
        }
    )

    db.add(document)
    await db.commit()

    await email_service.send_document_uploaded_email(
        to_email=current_user.email,
        user_name=current_user.full_name or "User",
        document_name="Company Registration"
    )

    return {
        "success": True,
        "message": "Company registration uploaded successfully",
        "document": {
            "type": "company_reg",
            "company_name": company_name,
            "registration_number": company_registration_number,
            "url": document_url,
            "verified": True,
            "verified_at": professional.company_reg_verified_at
        },
        "professional_verification": {
            "rera_verified": professional.rera_verified,
            "gst_verified": professional.gst_verified,
            "company_reg_verified": True
        },
        "next_step": "Submit for Verification"
    }
# ========== SUBMIT FOR VERIFICATION ==========

@router.post(
    "/submit",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_roles(["buyer", "seller", "agent", "builder"]))]
)
async def submit_for_verification(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Submit KYC for admin verification
    """

    result = await db.execute(
        select(KYCVerification).where(KYCVerification.user_id == current_user.id)
    )
    kyc = result.scalars().first()

    if not kyc:
        raise HTTPException(
            status_code=404,
            detail="No KYC records found. Please upload your documents first."
        )

    professional_kyc = None

    if current_user.user_type in [UserType.AGENT.value, UserType.BUILDER.value]:

        result = await db.execute(
            select(ProfessionalKYC).where(ProfessionalKYC.kyc_id == kyc.id)
        )
        professional_kyc = result.scalars().first()

    can_submit, errors = KYCService.can_submit_for_verification(
        kyc,
        professional_kyc,
        current_user.user_type
    )

    if not can_submit:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot submit: {', '.join(errors)}"
        )

    if kyc.verification_status == VerificationStatus.APPROVED.value:
        raise HTTPException(
            status_code=400,
            detail="Your KYC is already approved"
        )

    if kyc.verification_status == VerificationStatus.PENDING.value:
        raise HTTPException(
            status_code=400,
            detail="Your KYC is already pending verification"
        )

    kyc.verification_status = VerificationStatus.PENDING.value
    kyc.submitted_at = datetime.utcnow()

    if professional_kyc:
        professional_kyc.verification_status = VerificationStatus.PENDING.value
        professional_kyc.submitted_at = datetime.utcnow()

    await db.commit()

    try:
        await email_service.send_kyc_submitted_email(
            to_email=current_user.email,
            user_name=current_user.full_name or "User",
            kyc_id=str(kyc.id)[:8],
            user_type=current_user.user_type
        )
    except Exception as e:
        logger.error(f"Failed to send KYC submission email: {e}")

    return {
        "success": True,
        "message": "KYC submitted for verification!",
        "status": "Pending",
        "estimated_time": "24-48 hours"
    }

# ========== GET KYC STATUS ==========

@router.get(
    "/status",
    response_model=KYCStatusResponse,
    dependencies=[Depends(require_roles(["buyer", "seller", "agent", "builder"]))]
)
async def get_kyc_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):

    result = await db.execute(
        select(KYCVerification).where(KYCVerification.user_id == current_user.id)
    )
    kyc = result.scalars().first()

    professional_kyc = None

    if kyc:
        result = await db.execute(
            select(ProfessionalKYC).where(ProfessionalKYC.kyc_id == kyc.id)
        )
        professional_kyc = result.scalars().first()

    if not kyc:
        return KYCStatusResponse(
            kyc_level=KYCLevel.BASIC.value,
            verification_status=VerificationStatus.NOT_STARTED.value,
            basic={
                "aadhaar_verified": False,
                "pan_verified": False
            },
            professional=None,
            can_list_property=False,
            can_act_as_agent=False,
            can_act_as_builder=False
        )

    basic_complete = kyc.aadhaar_verified and kyc.pan_verified
    can_list_property = basic_complete

    can_act_as_agent = False
    can_act_as_builder = False

    if professional_kyc and current_user.user_type in [UserType.AGENT.value, UserType.BUILDER.value]:

        prof_complete = (
            professional_kyc.rera_verified and
            professional_kyc.gst_verified
        )

        if current_user.user_type == UserType.BUILDER.value:
            prof_complete = prof_complete and professional_kyc.company_reg_verified

        if prof_complete and basic_complete:
            can_act_as_agent = True

            if current_user.user_type == UserType.BUILDER.value:
                can_act_as_builder = True

    basic_response = {
        "aadhaar_verified": kyc.aadhaar_verified,
        "pan_verified": kyc.pan_verified,
        "aadhaar_number": mask_aadhaar(kyc.aadhaar_number) if kyc.aadhaar_number else None,
        "pan_number": mask_pan(kyc.pan_number) if kyc.pan_number else None,
        "aadhaar_document_url": kyc.aadhaar_document_url,
        "pan_document_url": kyc.pan_document_url
    }

    professional_response = None

    if professional_kyc:
        professional_response = {
            "rera_verified": professional_kyc.rera_verified,
            "gst_verified": professional_kyc.gst_verified,
            "company_reg_verified": professional_kyc.company_reg_verified if current_user.user_type == UserType.BUILDER.value else False,
            "rera_license_number": professional_kyc.rera_license_number,
            "rera_state": professional_kyc.rera_state,
            "rera_expiry_date": professional_kyc.rera_expiry_date,
            "gst_number": professional_kyc.gst_number[-4:] if professional_kyc.gst_number else None,
            "company_name": professional_kyc.company_name,
            "company_registration_number": professional_kyc.company_registration_number
        }

    return KYCStatusResponse(
        kyc_level=kyc.kyc_level,
        verification_status=kyc.verification_status,
        basic=basic_response,
        professional=professional_response,
        can_list_property=can_list_property,
        can_act_as_agent=can_act_as_agent,
        can_act_as_builder=can_act_as_builder,
        rejection_reason=kyc.rejection_reason
    )

# ========== GET KYC REQUIREMENTS ==========

@router.get("/requirements", status_code=status.HTTP_200_OK)
async def get_kyc_requirements(
    current_user: User = Depends(get_current_user)
):
    """
    Get KYC requirements based on user type
    """
    basic_requirements = KYCService.get_basic_document_requirements()
    
    response = {
        "user_type": current_user.user_type,
        "basic_requirements": basic_requirements,
        "requires_professional": KYCService.requires_professional_kyc(current_user.user_type)
    }
    
    if KYCService.requires_professional_kyc(current_user.user_type):
        response["professional_requirements"] = KYCService.get_professional_document_requirements(current_user.user_type)
    
    return response


# ========== GET KYC DASHBOARD ==========

@router.get(
    "/dashboard",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_roles(["buyer", "seller", "agent", "builder"]))]
)
async def kyc_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):

    result = await db.execute(
        select(KYCVerification).where(KYCVerification.user_id == current_user.id)
    )
    kyc = result.scalars().first()

    professional_kyc = None

    if kyc:
        result = await db.execute(
            select(ProfessionalKYC).where(ProfessionalKYC.kyc_id == kyc.id)
        )
        professional_kyc = result.scalars().first()

    if not kyc:

        basic_reqs = KYCService.get_basic_document_requirements()

        pending = [
            {
                "name": req["name"],
                "description": req.get("description", ""),
                "category": "basic"
            }
            for req in basic_reqs
        ]

        response = {
            "status": "not_started",
            "message": "Start your KYC verification to unlock all features",
            "call_to_action": "Upload Aadhaar Card",
            "features_unlocked": ["Browse Properties", "Save Searches"],
            "features_locked": ["Contact Sellers", "List Properties"],
            "progress": 0,
            "completed_documents": [],
            "pending_documents": pending,
            "total_documents": len(basic_reqs),
            "completed_count": 0
        }

        if KYCService.requires_professional_kyc(current_user.user_type):

            prof_reqs = KYCService.get_professional_document_requirements(current_user.user_type)

            response["pending_documents"].extend([
                {
                    "name": req["name"],
                    "description": req.get("description", ""),
                    "category": "professional"
                }
                for req in prof_reqs
            ])

            response["total_documents"] += len(prof_reqs)
            response["features_locked"].extend(["Act as Agent", "List as Builder"])

        return response

    completed = []
    pending = []

    if kyc.aadhaar_verified and kyc.aadhaar_document_url:
        completed.append({
            "name": "Aadhaar Card",
            "category": "basic",
            "verified_at": kyc.aadhaar_verified_at
        })
    else:
        pending.append({
            "name": "Aadhaar Card",
            "description": "Government identity proof with 12-digit number",
            "category": "basic"
        })

    if kyc.pan_verified and kyc.pan_document_url:
        completed.append({
            "name": "PAN Card",
            "category": "basic",
            "verified_at": kyc.pan_verified_at
        })
    else:
        pending.append({
            "name": "PAN Card",
            "description": "Tax identification card with 10-digit PAN",
            "category": "basic"
        })

    if professional_kyc:

        if professional_kyc.rera_verified and professional_kyc.rera_document_url:
            completed.append({
                "name": "RERA License",
                "category": "professional",
                "verified_at": professional_kyc.rera_verified_at
            })
        else:
            pending.append({
                "name": "RERA License",
                "description": "Real Estate Regulatory Authority license",
                "category": "professional"
            })

        if professional_kyc.gst_verified and professional_kyc.gst_document_url:
            completed.append({
                "name": "GST Certificate",
                "category": "professional",
                "verified_at": professional_kyc.gst_verified_at
            })
        else:
            pending.append({
                "name": "GST Certificate",
                "description": "Goods and Services Tax registration",
                "category": "professional"
            })

        if current_user.user_type == UserType.BUILDER.value:

            if professional_kyc.company_reg_verified and professional_kyc.company_reg_document_url:
                completed.append({
                    "name": "Company Registration",
                    "category": "professional",
                    "verified_at": professional_kyc.company_reg_verified_at
                })
            else:
                pending.append({
                    "name": "Company Registration",
                    "description": "Company incorporation certificate",
                    "category": "professional"
                })

    total_docs = len(completed) + len(pending)
    progress = (len(completed) / total_docs * 100) if total_docs > 0 else 0

    next_step = "All Done!"

    if pending:
        next_step = pending[0]["name"]

    elif kyc.verification_status == VerificationStatus.NOT_STARTED.value:
        next_step = "Submit for Verification"

    elif kyc.verification_status == VerificationStatus.PENDING.value:
        next_step = "Pending Admin Verification"

    return {
        "overall_status": kyc.verification_status.title(),
        "kyc_level": kyc.kyc_level.title(),
        "progress": round(progress, 2),
        "completed_documents": completed,
        "pending_documents": pending,
        "total_documents": total_docs,
        "completed_count": len(completed),
        "next_step": next_step,
        "submitted_at": kyc.submitted_at,
        "verified_at": kyc.verified_at
    }