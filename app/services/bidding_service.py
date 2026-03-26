from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, cast, String
from fastapi import HTTPException

from app.models.lead import Lead
from app.models.bid import Bid
from app.models.agent_profile import AgentProfile
from app.schemas.bid import BidCreate
from app.services.platform_commission_service import CommissionService
from app.models.users import User


class BiddingService:

    @staticmethod
    async def place_bid(
        db: AsyncSession,
        lead_id: int,
        current_user: User,
        bid_in: BidCreate
    ) -> Bid:

        # 🔐 Only AGENT can bid
        if current_user.user_type != "AGENT":
            raise HTTPException(
                status_code=403,
                detail="Only agents can place bids"
            )

        agent_user_id = current_user.id
        agent_id_str = str(agent_user_id)

        # --------------------------------
        # Check Lead
        # --------------------------------
        result = await db.execute(
            select(Lead).where(Lead.id == lead_id)
        )

        lead = result.scalars().first()

        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found")

        if lead.status != "OPEN":
            raise HTTPException(status_code=400, detail="Lead is not OPEN")

        # --------------------------------
        # Check bidding time
        # --------------------------------
        if lead.bidding_ends_at:

            ends_at = lead.bidding_ends_at

            if ends_at.tzinfo:
                ends_at = ends_at.astimezone(timezone.utc).replace(tzinfo=None)

            if datetime.utcnow() > ends_at:
                raise HTTPException(
                    status_code=400,
                    detail="Bidding has ended"
                )

        # --------------------------------
        # Prevent duplicate bid
        # --------------------------------
        result = await db.execute(
            select(Bid).where(
                Bid.lead_id == lead_id,
                cast(Bid.agent_user_id, String) == agent_id_str
            )
        )

        if result.scalars().first():
            raise HTTPException(
                status_code=400,
                detail="Agent has already placed a bid"
            )

        # --------------------------------
        # Agent Profile
        # --------------------------------
        profile_result = await db.execute(
            select(AgentProfile).where(
                AgentProfile.user_id == agent_user_id
            )
        )

        profile = profile_result.scalars().first()

        specialization_match_score = 0.0
        experience_years = 0
        deals_closed = 0

        if profile:

            if profile.specialization and lead.property_type:

                if any(
                    pt.lower() in profile.specialization.lower()
                    for pt in lead.property_type
                ):
                    specialization_match_score = 0.8

            experience_years = profile.experience_years
            deals_closed = profile.deals_closed

        # --------------------------------
        # Create Bid
        # --------------------------------
        bid = Bid(
            lead_id=lead_id,
            agent_user_id=agent_id_str,
            bid_amount=bid_in.bid_amount,
            bid_message=bid_in.bid_message,
            experience_years=experience_years,
            deals_closed_in_area=deals_closed,
            specialization_match_score=specialization_match_score,
            status="ACTIVE"
        )

        db.add(bid)

        # --------------------------------
        # Update Lead
        # --------------------------------
        lead.bids_count += 1

        if lead.matched_agents is None:
            lead.matched_agents = []

        matched = list(lead.matched_agents)
        matched.append(agent_user_id)

        lead.matched_agents = matched

        await db.commit()
        await db.refresh(bid)

        return bid
