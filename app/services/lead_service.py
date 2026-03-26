from typing import List
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.lead import Lead
from app.models.notification import Notification
from app.schemas.lead import LeadCreate
from app.utils.security import encrypt_data


class LeadService:

    # --------------------------------
    # Quality Score Calculation
    # --------------------------------
    @staticmethod
    def calculate_quality_score(
        profile_completeness: float,
        has_verified_budget: bool,
        has_loan_preapproval: bool,
        timeframe_urgency: str
    ) -> float:

        urgency_weights = {
            "URGENT": 25,
            "HIGH": 15,
            "NORMAL": 5,
            "LOW": 0
        }

        urgency_weight = urgency_weights.get(timeframe_urgency.upper(), 5)

        verified_budget_val = 20 if has_verified_budget else 0
        loan_preapproval_val = 15 if has_loan_preapproval else 0

        quality_score = (
            (profile_completeness * 0.4)
            + verified_budget_val
            + loan_preapproval_val
            + urgency_weight
        )

        return round(quality_score, 2)

    # --------------------------------
    # Price Calculation
    # --------------------------------
    @staticmethod
    def calculate_prices(base_price: float, quality_score: float):

        multiplier = 1.0 + (quality_score / 100.0)

        final_price = base_price * multiplier

        return round(multiplier, 2), round(final_price, 2)

    # --------------------------------
    # Mask Contact
    # --------------------------------
    @staticmethod
    def _mask_contact(contact: str) -> str:

        if "@" in contact:
            name, domain = contact.split("@")
            return name[:2] + "****@" + domain

        return contact[:3] + "****" + contact[-2:]

    # --------------------------------
    # Create Lead
    # --------------------------------
    @staticmethod
    async def create_lead(
        db: AsyncSession,
        lead_in: LeadCreate,
        buyer_user_id
    ):

        optional_fields = [
            lead_in.buyer_name,
            lead_in.requirement_description,
            lead_in.bedrooms,
            lead_in.min_area_sqft,
            lead_in.max_area_sqft
        ]

        filled = [f for f in optional_fields if f]

        profile_completeness = (len(filled) / len(optional_fields)) * 100

        has_verified_budget = False
        has_loan_preapproval = False

        quality_score = LeadService.calculate_quality_score(
            profile_completeness,
            has_verified_budget,
            has_loan_preapproval,
            lead_in.timeframe_urgency
        )

        base_price = 500.0

        quality_multiplier, final_price = LeadService.calculate_prices(
            base_price,
            quality_score
        )

        # --------------------------
        # Contact Security
        # --------------------------
        encrypted_email = None
        encrypted_phone = None
        masked_contact = None

        if not lead_in.is_anonymous:

            encrypted_email = encrypt_data(lead_in.buyer_email)
            encrypted_phone = encrypt_data(lead_in.buyer_phone)

        else:
            masked_contact = LeadService._mask_contact(lead_in.buyer_email)

        lead = Lead(
            buyer_user_id=buyer_user_id,
            buyer_name=lead_in.buyer_name,
            buyer_phone=encrypted_phone,
            buyer_email=encrypted_email,
            buyer_contact_masked=masked_contact,
            is_anonymous=lead_in.is_anonymous,
            requirement_description=lead_in.requirement_description,
            property_type=lead_in.property_type,
            budget_min=lead_in.budget_min,
            budget_max=lead_in.budget_max,
            preferred_localities=lead_in.preferred_localities,
            bedrooms=lead_in.bedrooms,
            min_area_sqft=lead_in.min_area_sqft,
            max_area_sqft=lead_in.max_area_sqft,
            timeframe_urgency=lead_in.timeframe_urgency,
            profile_completeness=profile_completeness,
            has_verified_budget=has_verified_budget,
            has_loan_preapproval=has_loan_preapproval,
            quality_score=quality_score,
            quality_multiplier=quality_multiplier,
            base_price=base_price,
            final_price=final_price,
            status="OPEN",
            bidding_ends_at=datetime.now(timezone.utc) + timedelta(days=2),
            expires_at=datetime.now(timezone.utc) + timedelta(days=7),
            max_agents_to_contact=5
        )

        db.add(lead)

        await db.flush()

        # --------------------------------
        # Notification
        # --------------------------------
        notification = Notification(
            user_id=None,
            message=f"New lead posted: {lead.requirement_description}",
            notification_type="NEW_LEAD"
        )

        db.add(notification)

        await db.commit()

        await db.refresh(lead)

        return lead

    # --------------------------------
    # Get Lead
    # --------------------------------
    @staticmethod
    async def get_lead(db: AsyncSession, lead_id: int):

        result = await db.execute(
            select(Lead).where(Lead.id == lead_id)
        )

        return result.scalars().first()

    # --------------------------------
    # Get Open Leads
    # --------------------------------
    @staticmethod
    async def get_open_leads(db: AsyncSession):

        now = datetime.now(timezone.utc)

        result = await db.execute(
            select(Lead)
            .where(
                Lead.status == "OPEN",
                Lead.bidding_ends_at > now
            )
        )

        return list(result.scalars().all())
