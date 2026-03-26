from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from fastapi.responses import FileResponse
from uuid import UUID
from datetime import datetime

from app.core.database import get_db
from app.utils.security import get_current_user

from app.models.users import User
from app.models.verification_reports import VerificationReport

from app.services.report_generation_service import generate_verification_report


router = APIRouter(
    prefix="/reports",
    tags=["Verification Reports"],
)


# =====================================================
# ROLE CHECKERS
# =====================================================

async def get_current_admin(current_user: User = Depends(get_current_user)):

    if current_user.user_type != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admin can generate reports"
        )

    return current_user


async def get_current_buyer(current_user: User = Depends(get_current_user)):

    if current_user.user_type != "buyer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only buyers can access this resource"
        )

    return current_user


# =====================================================
# BUYER REPORT HISTORY
# =====================================================

@router.get("/me")
async def my_reports(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_buyer)
):

    result = await db.execute(
        select(VerificationReport).where(
            VerificationReport.user_id == current_user.id
        )
    )

    return result.scalars().all()

# =====================================================
# GENERATE REPORT (ADMIN ONLY)
# =====================================================

@router.post("/{verification_request_id}")
async def generate_report(
    verification_request_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):

    return await generate_verification_report(
        db,
        verification_request_id,
    )


# =====================================================
# VIEW REPORT
# BUYER (OWNER) OR ADMIN
# =====================================================

@router.get("/{report_id}")
async def view_report(
    report_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    result = await db.execute(
        select(VerificationReport).where(
            VerificationReport.id == report_id
        )
    )

    report = result.scalars().first()

    if not report:
        raise HTTPException(404, "Report not found")

    # Buyer can only see their own report
    if current_user.user_type == "buyer":
        if report.user_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="Not authorized to view this report"
            )

    # Agents and sellers cannot access reports
    if current_user.user_type in ["agent", "seller"]:
        raise HTTPException(
            status_code=403,
            detail="Access denied only buyers and admins can view reports"
        )

    return report


# =====================================================
# DOWNLOAD REPORT
# =====================================================

@router.get("/{report_id}/download")
async def download_report(
    report_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    result = await db.execute(
        select(VerificationReport).where(
            VerificationReport.id == report_id
        )
    )

    report = result.scalars().first()

    if not report:
        raise HTTPException(404, "Report not found")

    # Buyer restriction
    if current_user.user_type == "buyer":
        if report.user_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="Not authorized"
            )

    if current_user.user_type in ["agent", "seller"]:
        raise HTTPException(
            status_code=403,
            detail="Access denied only buyers and admins can download reports"
        )

    report.download_count = (report.download_count or 0) + 1
    report.last_accessed_at = datetime.utcnow()

    await db.commit()

    return FileResponse(
        report.pdf_url,
        media_type="application/pdf",
        filename="verification_report.pdf"
    )


