from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from datetime import date

from app.models.kyc import ProfessionalKYC


async def get_rera_status(db: AsyncSession, user_id):

    result = await db.execute(
        select(ProfessionalKYC).where(
            ProfessionalKYC.user_id == user_id
        )
    )

    kyc = result.scalars().first()

    if not kyc:
        return None

    expiry_message = "RERA expiry date not available"

    if kyc.rera_expiry_date:

        today = date.today()
        remaining_days = (kyc.rera_expiry_date - today).days

        if remaining_days < 0:
            expiry_message = f"RERA expired {-remaining_days} days ago"
        else:
            expiry_message = f"RERA expires in {remaining_days} days"

    return {
        "rera_registration_number": kyc.rera_license_number,
        "rera_state": kyc.rera_state,
        "rera_expiry_date": kyc.rera_expiry_date,
        "rera_verified": kyc.rera_verified,
        "expiry_status": expiry_message
    }


# =====================================================
# CHECK IF BUILDER RERA IS EXPIRING
# =====================================================

async def expiring_rera(db: AsyncSession, user_id):

    result = await db.execute(
        select(ProfessionalKYC).where(
            ProfessionalKYC.user_id == user_id
        )
    )

    kyc = result.scalars().first()

    if not kyc or not kyc.rera_expiry_date:
        return None

    today = date.today()

    remaining_days = (kyc.rera_expiry_date - today).days

    return {
        "expiry_date": kyc.rera_expiry_date,
        "remaining_days": remaining_days
    }