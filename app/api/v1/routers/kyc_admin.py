from fastapi import APIRouter, Depends, HTTPException, status, Query, Body
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import uuid
import logging
from sqlalchemy import select, func,or_,update
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional, Dict, Any
from app.core.database import get_db
from app.models.users import User, AccountStatus, UserType
from app.models.kyc import KYCVerification, ProfessionalKYC, VerificationStatus, KYCLevel
from app.services.kyc_service import KYCService
from app.services.email_service import EmailService
from app.utils.security import get_current_user
from app.schemas.kyc import (
    AdminKYCVerificationSchema, AdminPendingKYCSchema,
    AdminKYCVerifyRequest,BasicKYCStatusResponse, ProfessionalKYCStatusResponse
)

router = APIRouter()
logger = logging.getLogger(__name__)
email_service = EmailService()

# ========== ADMIN PERMISSION CHECK ==========
async def require_admin(
    current_user: User = Depends(get_current_user)
):
    """Check if current user is admin"""
    if current_user.user_type != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user

# ========== GET KYC STATISTICS ==========

@router.get("/kyc/statistics")
async def get_kyc_statistics(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):

    total = await db.scalar(select(func.count()).select_from(KYCVerification))

    pending = await db.scalar(
        select(func.count()).select_from(KYCVerification).where(
            KYCVerification.verification_status == VerificationStatus.PENDING.value
        )
    )

    approved = await db.scalar(
        select(func.count()).select_from(KYCVerification).where(
            KYCVerification.verification_status == VerificationStatus.APPROVED.value
        )
    )

    rejected = await db.scalar(
        select(func.count()).select_from(KYCVerification).where(
            KYCVerification.verification_status == VerificationStatus.REJECTED.value
        )
    )

    aadhaar_verified = await db.scalar(
        select(func.count()).select_from(KYCVerification).where(
            KYCVerification.aadhaar_verified == True
        )
    )

    pan_verified = await db.scalar(
        select(func.count()).select_from(KYCVerification).where(
            KYCVerification.pan_verified == True
        )
    )

    both_verified = await db.scalar(
        select(func.count()).select_from(KYCVerification).where(
            KYCVerification.aadhaar_verified == True,
            KYCVerification.pan_verified == True
        )
    )

    professional_count = await db.scalar(
        select(func.count()).select_from(ProfessionalKYC)
    )

    rera_verified = await db.scalar(
        select(func.count()).select_from(ProfessionalKYC).where(
            ProfessionalKYC.rera_verified == True
        )
    )

    gst_verified = await db.scalar(
        select(func.count()).select_from(ProfessionalKYC).where(
            ProfessionalKYC.gst_verified == True
        )
    )

    return {
        "total": total,
        "pending": pending,
        "approved": approved,
        "rejected": rejected,
        "completion_rate": round((approved / total * 100), 2) if total else 0,
        "documents": {
            "aadhaar_verified": aadhaar_verified,
            "pan_verified": pan_verified,
            "both_verified": both_verified
        },
        "professional": {
            "total": professional_count,
            "rera_verified": rera_verified,
            "gst_verified": gst_verified
        }
    }
# ========== GET ALL PENDING KYC ==========
@router.get("/kyc/pending")
async def get_pending_kyc(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):

    result = await db.execute(
        select(KYCVerification)
        .where(KYCVerification.verification_status == VerificationStatus.PENDING.value)
        .offset(skip)
        .limit(limit)
    )

    pending_kyc = result.scalars().all()

    listings = []

    for kyc in pending_kyc:

        result = await db.execute(
            select(User).where(User.id == kyc.user_id)
        )
        user = result.scalars().first()

        result = await db.execute(
            select(ProfessionalKYC).where(ProfessionalKYC.kyc_id == kyc.id)
        )
        professional_kyc = result.scalars().first()

        missing = []

        if not kyc.aadhaar_verified:
            missing.append("Aadhaar Card")

        if not kyc.pan_verified:
            missing.append("PAN Card")

        if user and user.user_type in ["agent", "builder"]:

            if professional_kyc:

                if not professional_kyc.rera_verified:
                    missing.append("RERA License")

                if not professional_kyc.gst_verified:
                    missing.append("GST Certificate")

                if user.user_type == "builder" and not professional_kyc.company_reg_verified:
                    missing.append("Company Registration")

            else:
                missing.append("Professional KYC not started")

        data = {
            "id": kyc.id,
            "user_id": kyc.user_id,
            "user_name": user.full_name if user else "Unknown",
            "user_email": user.email if user else "Unknown",
            "user_phone": user.phone if user else "Unknown",
            "user_type": user.user_type if user else "Unknown",
            "kyc_level": kyc.kyc_level,
            "submitted_at": kyc.submitted_at,
            "missing_documents": missing,
            "documents_status": {
                "aadhaar": {
                    "verified": kyc.aadhaar_verified,
                    "number": kyc.aadhaar_number[-4:] if kyc.aadhaar_number else None,
                    "uploaded": bool(kyc.aadhaar_document_url)
                },
                "pan": {
                    "verified": kyc.pan_verified,
                    "number": kyc.pan_number[-4:] if kyc.pan_number else None,
                    "uploaded": bool(kyc.pan_document_url)
                }
            }
        }

        if professional_kyc:

            data["professional_documents"] = {
                "rera": {
                    "verified": professional_kyc.rera_verified,
                    "license_number": professional_kyc.rera_license_number,
                    "uploaded": bool(professional_kyc.rera_document_url)
                },
                "gst": {
                    "verified": professional_kyc.gst_verified,
                    "number": professional_kyc.gst_number[-4:] if professional_kyc.gst_number else None,
                    "uploaded": bool(professional_kyc.gst_document_url)
                }
            }

            if user and user.user_type == "builder":
                data["professional_documents"]["company"] = {
                    "verified": professional_kyc.company_reg_verified,
                    "name": professional_kyc.company_name,
                    "registration": professional_kyc.company_registration_number,
                    "uploaded": bool(professional_kyc.company_reg_document_url)
                }

        listings.append(data)

    return {
        "success": True,
        "total": len(listings),
        "skip": skip,
        "limit": limit,
        "pending_count": len(listings),
        "listings": listings
    }

# ========== GET ALL KYC (WITH FILTERS) ==========


@router.get("/kyc/all")
async def get_all_kyc(
    status: Optional[str] = Query(None),
    user_type: Optional[str] = Query(None),
    kyc_level: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):

    query = select(KYCVerification)

    if status:
        query = query.where(KYCVerification.verification_status == status)

    if kyc_level:
        query = query.where(KYCVerification.kyc_level == kyc_level)

    if user_type:
        query = query.join(User, User.id == KYCVerification.user_id).where(
            User.user_type == user_type
        )

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(
        KYCVerification.submitted_at.desc().nulls_last()
    ).offset(skip).limit(limit)

    result = await db.execute(query)
    kyc_records = result.scalars().all()

    records = []

    for kyc in kyc_records:

        result = await db.execute(select(User).where(User.id == kyc.user_id))
        user = result.scalars().first()

        result = await db.execute(
            select(ProfessionalKYC).where(ProfessionalKYC.kyc_id == kyc.id)
        )
        professional_kyc = result.scalars().first()

        documents = {
            "aadhaar": {
                "verified": kyc.aadhaar_verified,
                "has_document": bool(kyc.aadhaar_document_url),
                "verified_at": kyc.aadhaar_verified_at
            },
            "pan": {
                "verified": kyc.pan_verified,
                "has_document": bool(kyc.pan_document_url),
                "verified_at": kyc.pan_verified_at
            }
        }

        if professional_kyc:

            documents["rera"] = {
                "verified": professional_kyc.rera_verified,
                "has_document": bool(professional_kyc.rera_document_url),
                "verified_at": professional_kyc.rera_verified_at,
                "license_number": professional_kyc.rera_license_number,
                "state": professional_kyc.rera_state,
                "expiry_date": professional_kyc.rera_expiry_date
            }

            documents["gst"] = {
                "verified": professional_kyc.gst_verified,
                "has_document": bool(professional_kyc.gst_document_url),
                "verified_at": professional_kyc.gst_verified_at,
                "gst_number": professional_kyc.gst_number[-4:] if professional_kyc.gst_number else None
            }

            if user and user.user_type == UserType.BUILDER.value:
                documents["company"] = {
                    "verified": professional_kyc.company_reg_verified,
                    "has_document": bool(professional_kyc.company_reg_document_url),
                    "verified_at": professional_kyc.company_reg_verified_at,
                    "company_name": professional_kyc.company_name,
                    "registration_number": professional_kyc.company_registration_number
                }

        records.append({
            "id": kyc.id,
            "user_id": kyc.user_id,
            "user_name": user.full_name if user else None,
            "user_email": user.email if user else None,
            "user_type": user.user_type if user else None,
            "user_status": user.account_status if user else None,
            "kyc_level": kyc.kyc_level,
            "verification_status": kyc.verification_status,
            "documents": documents,
            "submitted_at": kyc.submitted_at,
            "verified_at": kyc.verified_at,
            "verified_by": kyc.verified_by,
            "rejection_reason": kyc.rejection_reason
        })

    return {
        "total": total,
        "records": records,
        "filters": {
            "status": status,
            "user_type": user_type,
            "kyc_level": kyc_level
        }
    }

# ========== SEARCH KYC ==========
@router.get("/kyc/search")
async def search_kyc(
    query: str = Query(..., min_length=3),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):

    result = await db.execute(
        select(User).where(
            or_(
                User.email.ilike(f"%{query}%"),
                User.full_name.ilike(f"%{query}%"),
                User.phone.ilike(f"%{query}%")
            )
        )
    )

    users = result.scalars().all()
    user_ids = [user.id for user in users]

    result = await db.execute(
        select(KYCVerification).where(
            or_(
                KYCVerification.user_id.in_(user_ids),
                KYCVerification.aadhaar_number.like(f"%{query}%"),
                KYCVerification.pan_number.like(f"%{query}%")
            )
        )
    )

    kyc_records = result.scalars().all()

    result = await db.execute(
        select(ProfessionalKYC).where(
            or_(
                ProfessionalKYC.rera_license_number.ilike(f"%{query}%"),
                ProfessionalKYC.gst_number.ilike(f"%{query}%"),
                ProfessionalKYC.company_registration_number.ilike(f"%{query}%"),
                ProfessionalKYC.company_name.ilike(f"%{query}%")
            )
        )
    )

    professional_records = result.scalars().all()

    kyc_ids = set()
    results = []

    for kyc in kyc_records:

        if kyc.id not in kyc_ids:

            kyc_ids.add(kyc.id)

            result = await db.execute(select(User).where(User.id == kyc.user_id))
            user = result.scalars().first()

            result = await db.execute(
                select(ProfessionalKYC).where(ProfessionalKYC.kyc_id == kyc.id)
            )
            professional_kyc = result.scalars().first()

            results.append({
                "id": kyc.id,
                "user_id": kyc.user_id,
                "user_name": user.full_name if user else None,
                "user_email": user.email if user else None,
                "user_type": user.user_type if user else None,
                "kyc_level": kyc.kyc_level,
                "verification_status": kyc.verification_status,
                "has_professional_kyc": professional_kyc is not None,
                "submitted_at": kyc.submitted_at
            })

    for prof in professional_records:

        result = await db.execute(
            select(KYCVerification).where(KYCVerification.id == prof.kyc_id)
        )

        kyc = result.scalars().first()

        if kyc and kyc.id not in kyc_ids:

            kyc_ids.add(kyc.id)

            result = await db.execute(select(User).where(User.id == kyc.user_id))
            user = result.scalars().first()

            results.append({
                "id": kyc.id,
                "user_id": kyc.user_id,
                "user_name": user.full_name if user else None,
                "user_email": user.email if user else None,
                "user_type": user.user_type if user else None,
                "kyc_level": kyc.kyc_level,
                "verification_status": kyc.verification_status,
                "has_professional_kyc": True,
                "submitted_at": kyc.submitted_at
            })

    return {
        "query": query,
        "total_results": len(results),
        "results": results
    }

# ========== GET KYC DETAILS ==========

@router.get("/kyc/{kyc_id}", response_model=AdminKYCVerificationSchema)
async def get_kyc_details(
    kyc_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):

    result = await db.execute(
        select(KYCVerification).where(KYCVerification.id == kyc_id)
    )
    kyc = result.scalars().first()

    if not kyc:
        raise HTTPException(status_code=404, detail="KYC record not found")

    result = await db.execute(select(User).where(User.id == kyc.user_id))
    user = result.scalars().first()

    result = await db.execute(
        select(ProfessionalKYC).where(ProfessionalKYC.kyc_id == kyc.id)
    )
    professional_kyc = result.scalars().first()

    basic_info = BasicKYCStatusResponse(
        aadhaar_verified=kyc.aadhaar_verified,
        pan_verified=kyc.pan_verified,
        aadhaar_number=kyc.aadhaar_number[-4:] if kyc.aadhaar_number else None,
        aadhaar_document_url=kyc.aadhaar_document_url,
        pan_number=kyc.pan_number[-4:] if kyc.pan_number else None,
        pan_document_url=kyc.pan_document_url
    )

    professional_info = None

    if professional_kyc:
        professional_info = ProfessionalKYCStatusResponse(
            rera_verified=professional_kyc.rera_verified,
            gst_verified=professional_kyc.gst_verified,
            company_reg_verified=professional_kyc.company_reg_verified,
            rera_license_number=professional_kyc.rera_license_number,
            rera_state=professional_kyc.rera_state,
            rera_expiry_date=professional_kyc.rera_expiry_date,
            rera_document_url=professional_kyc.rera_document_url,
            gst_number=professional_kyc.gst_number[-4:] if professional_kyc.gst_number else None,
            gst_document_url=professional_kyc.gst_document_url,
            company_name=professional_kyc.company_name,
            company_registration_number=professional_kyc.company_registration_number,
            company_reg_document_url=professional_kyc.company_reg_document_url
        )

        if user and user.user_type == UserType.BUILDER.value:
            professional_info.company = {
                "company_name": professional_kyc.company_name,
                "registration_number": professional_kyc.company_registration_number,
                "verified": professional_kyc.company_reg_verified,
                "verified_at": professional_kyc.company_reg_verified_at,
                "document_url": professional_kyc.company_reg_document_url
            }

    return AdminKYCVerificationSchema(
        id=kyc.id,
        user_id=kyc.user_id,
        user_name=user.full_name if user else None,
        user_email=user.email if user else None,
        user_type=user.user_type if user else None,
        kyc_level=kyc.kyc_level,
        verification_status=kyc.verification_status,
        basic=basic_info,
        professional=professional_info,
        submitted_at=kyc.submitted_at,
        verified_at=kyc.verified_at,
        verified_by=kyc.verified_by,
        rejection_reason=kyc.rejection_reason
    )

# ========== APPROVE KYC ==========
@router.post("/kyc/{kyc_id}/approve")
async def approve_kyc(
    kyc_id: uuid.UUID,
    notes: Optional[str] = Body(None, embed=True),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):

    result = await db.execute(
        select(KYCVerification).where(KYCVerification.id == kyc_id)
    )
    kyc = result.scalars().first()

    if not kyc:
        raise HTTPException(status_code=404, detail="KYC record not found")

    if kyc.verification_status == VerificationStatus.APPROVED.value:
        raise HTTPException(status_code=400, detail="KYC is already approved")

    result = await db.execute(select(User).where(User.id == kyc.user_id))
    user = result.scalars().first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    result = await db.execute(
        select(ProfessionalKYC).where(ProfessionalKYC.kyc_id == kyc.id)
    )
    professional_kyc = result.scalars().first()

    kyc.verification_status = VerificationStatus.APPROVED.value
    kyc.verified_at = datetime.utcnow()
    kyc.verified_by = admin.id
    kyc.rejection_reason = None

    if professional_kyc:
        professional_kyc.verification_status = VerificationStatus.APPROVED.value
        professional_kyc.verified_at = datetime.utcnow()
        professional_kyc.verified_by = admin.id
        professional_kyc.rejection_reason = None

    KYCService.update_kyc_level(kyc, professional_kyc, user.user_type)

    await db.commit()

    try:
        await email_service.send_kyc_approved_email(
            to_email=user.email,
            user_name=user.full_name or "User",
            kyc_level=kyc.kyc_level
        )
        logger.info(f"KYC approval email sent to {user.email}")

    except Exception as e:
        logger.error(f"Failed to send KYC approval email: {e}")

    return {
        "success": True,
        "message": "KYC approved successfully!",
        "user_id": str(user.id),
        "user_email": user.email,
        "user_name": user.full_name,
        "kyc_level": kyc.kyc_level,
        "verified_at": kyc.verified_at,
        "notes": notes
    }

# ========== REJECT KYC ==========

@router.post("/kyc/{kyc_id}/reject")
async def reject_kyc(
    kyc_id: uuid.UUID,
    request: AdminKYCVerifyRequest,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):

    if not request.rejection_reason:
        raise HTTPException(
            status_code=400,
            detail="Rejection reason is required"
        )

    result = await db.execute(
        select(KYCVerification).where(KYCVerification.id == kyc_id)
    )
    kyc = result.scalars().first()

    if not kyc:
        raise HTTPException(status_code=404, detail="KYC record not found")

    if kyc.verification_status == VerificationStatus.REJECTED.value:
        raise HTTPException(status_code=400, detail="KYC is already rejected")

    result = await db.execute(select(User).where(User.id == kyc.user_id))
    user = result.scalars().first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    result = await db.execute(
        select(ProfessionalKYC).where(ProfessionalKYC.kyc_id == kyc.id)
    )
    professional_kyc = result.scalars().first()

    kyc.verification_status = VerificationStatus.REJECTED.value
    kyc.verified_at = datetime.utcnow()
    kyc.verified_by = admin.id
    kyc.rejection_reason = request.rejection_reason

    if professional_kyc:
        professional_kyc.verification_status = VerificationStatus.REJECTED.value
        professional_kyc.verified_at = datetime.utcnow()
        professional_kyc.verified_by = admin.id
        professional_kyc.rejection_reason = request.rejection_reason

    KYCService.update_kyc_level(kyc, professional_kyc, user.user_type)

    await db.commit()

    try:
        await email_service.send_kyc_rejected_email(
            to_email=user.email,
            user_name=user.full_name or "User",
            reason=request.rejection_reason
        )
        logger.info(f"KYC rejection email sent to {user.email}")

    except Exception as e:
        logger.error(f"Failed to send KYC rejection email: {e}")

    return {
        "success": True,
        "message": "KYC rejected",
        "user_id": str(user.id),
        "user_email": user.email,
        "user_name": user.full_name,
        "rejection_reason": request.rejection_reason,
        "rejected_at": kyc.verified_at
    }

# ========== SUSPEND USER ==========

@router.post("/users/{user_id}/suspend")
async def suspend_user(
    user_id: uuid.UUID,
    reason: str = Body(..., embed=True),
    duration_days: Optional[int] = Body(None, embed=True),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalars().first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.user_type == "admin":
        raise HTTPException(status_code=403, detail="Cannot suspend admin users")

    if user.account_status == AccountStatus.SUSPENDED.value:
        raise HTTPException(status_code=400, detail="User is already suspended")

    suspended_until = None
    if duration_days:
        suspended_until = datetime.utcnow() + timedelta(days=duration_days)

    old_status = user.account_status

    user.account_status = AccountStatus.SUSPENDED.value
    user.is_active = False
    user.suspended_at = datetime.utcnow()
    user.suspended_by = admin.id
    user.suspension_reason = reason
    user.suspended_until = suspended_until

    from app.models.session import UserSessions

    await db.execute(
        update(UserSessions)
        .where(
            UserSessions.user_id == user.id,
            UserSessions.is_active == True
        )
        .values(
            is_active=False,
            revoked_at=datetime.utcnow(),
            revocation_reason=f"User suspended: {reason}"
        )
    )

    await db.commit()

    try:
        await email_service.send_account_suspended_email(
            to_email=user.email,
            user_name=user.full_name or "User",
            reason=reason,
            duration=f"{duration_days} days" if duration_days else "Permanent",
            suspended_until=suspended_until
        )
        logger.info(f"Suspension email sent to {user.email}")

    except Exception as e:
        logger.error(f"Failed to send suspension email: {e}")

    return {
        "success": True,
        "message": f"User {'temporarily' if duration_days else 'permanently'} suspended",
        "user_id": str(user.id),
        "user_email": user.email,
        "user_name": user.full_name,
        "reason": reason,
        "suspended_at": user.suspended_at,
        "suspended_until": suspended_until,
        "previous_status": old_status
    }

# ========== GET USER MANAGEMENT DASHBOARD ==========


@router.get("/users/dashboard")
async def get_user_management_dashboard(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):

    total_users = await db.scalar(select(func.count()).select_from(User))

    active_users = await db.scalar(
        select(func.count()).select_from(User).where(User.is_active == True)
    )

    suspended_users = await db.scalar(
        select(func.count()).select_from(User).where(
            User.account_status == AccountStatus.SUSPENDED.value
        )
    )

    users_by_type = {}

    for user_type in ["buyer", "seller", "agent", "builder", "admin"]:
        count = await db.scalar(
            select(func.count()).select_from(User).where(User.user_type == user_type)
        )
        users_by_type[user_type] = count

    total_kyc = await db.scalar(select(func.count()).select_from(KYCVerification))

    pending_kyc = await db.scalar(
        select(func.count()).select_from(KYCVerification).where(
            KYCVerification.verification_status == VerificationStatus.PENDING.value
        )
    )

    approved_kyc = await db.scalar(
        select(func.count()).select_from(KYCVerification).where(
            KYCVerification.verification_status == VerificationStatus.APPROVED.value
        )
    )

    rejected_kyc = await db.scalar(
        select(func.count()).select_from(KYCVerification).where(
            KYCVerification.verification_status == VerificationStatus.REJECTED.value
        )
    )

    total_professional = await db.scalar(select(func.count()).select_from(ProfessionalKYC))

    pending_professional = await db.scalar(
        select(func.count()).select_from(ProfessionalKYC).where(
            ProfessionalKYC.verification_status == VerificationStatus.PENDING.value
        )
    )

    approved_professional = await db.scalar(
        select(func.count()).select_from(ProfessionalKYC).where(
            ProfessionalKYC.verification_status == VerificationStatus.APPROVED.value
        )
    )

    result = await db.execute(
        select(User).order_by(User.created_at.desc()).limit(10)
    )
    recent_users = result.scalars().all()

    return {
        "user_stats": {
            "total": total_users,
            "active": active_users,
            "suspended": suspended_users,
            "inactive": total_users - active_users
        },
        "users_by_type": users_by_type,
        "kyc_stats": {
            "total": total_kyc,
            "pending": pending_kyc,
            "approved": approved_kyc,
            "rejected": rejected_kyc,
            "completion_rate": round((approved_kyc / total_kyc * 100) if total_kyc else 0, 2)
        },
        "professional_kyc_stats": {
            "total": total_professional,
            "pending": pending_professional,
            "approved": approved_professional,
            "rejection_rate": round(
                ((total_professional - approved_professional) / total_professional * 100)
                if total_professional else 0,
                2
            )
        },
        "recent_users": [
            {
                "id": user.id,
                "name": user.full_name,
                "email": user.email,
                "type": user.user_type,
                "status": user.account_status,
                "created_at": user.created_at
            }
            for user in recent_users
        ]
    }