from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from datetime import datetime
import uuid
from uuid import UUID

from fastapi import HTTPException, status

from app.models.lead_bids import LeadBids
from app.models.leads import Leads
from app.models.commissions import Commissions

from app.services.agent_accountability_service import sync_agent_profile_metrics
from app.services.commission_service import create_commission_record


# =====================================================
# PLACE BID (AGENT)
# =====================================================

async def place_bid(
    db: AsyncSession,
    agent_id,
    data
):

    # -----------------------------
    # Check Lead Exists
    # -----------------------------

    result = await db.execute(
        select(Leads).where(Leads.id == data.lead_id)
    )
    lead = result.scalars().first()

    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found"
        )

    # -----------------------------
    # Prevent Duplicate Bid
    # -----------------------------

    existing = await db.execute(
        select(LeadBids).where(
            LeadBids.lead_id == data.lead_id,
            LeadBids.agent_user_id == agent_id
        )
    )

    if existing.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You have already submitted a bid for this lead"
        )

    # -----------------------------
    # Create Bid
    # -----------------------------

    bid = LeadBids(
        id=uuid.uuid4(),
        lead_id=data.lead_id,
        agent_user_id=agent_id,
        bid_amount=data.bid_amount,
        bid_message=data.bid_message,
        experience_years=data.experience_years,
        deals_closed_in_area=data.deals_closed_in_area,
        average_closure_time_days=data.average_closure_time_days,
        specialization_match_score=data.specialization_match_score,
        status="SUBMITTED",
        is_winner=False,
        created_at=datetime.utcnow()
    )

    db.add(bid)

    # update bid count
    lead.bids_count = (lead.bids_count or 0) + 1

    await db.commit()
    await db.refresh(bid)

    return bid


# =====================================================
# GET BIDS FOR LEAD (BUILDER VIEW)
# =====================================================

async def get_bids_for_lead(db: AsyncSession, lead_id):

    result = await db.execute(
        select(LeadBids).where(LeadBids.lead_id == lead_id)
    )

    bids = result.scalars().all()

    if not bids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No bids found for this lead"
        )

    return bids


# =====================================================
# AGENT MY BIDS
# =====================================================

async def get_agent_bids(db: AsyncSession, agent_id):

    result = await db.execute(
        select(LeadBids).where(
            LeadBids.agent_user_id == agent_id
        )
    )

    return result.scalars().all()


# =====================================================
# SELECT WINNER
# =====================================================

async def select_winning_bid(
    db: AsyncSession,
    lead_id,
    bid_id,
    deal_value: float
):

    # -----------------------------
    # Fetch Lead
    # -----------------------------

    lead_result = await db.execute(
        select(Leads).where(Leads.id == lead_id)
    )
    lead = lead_result.scalars().first()

    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found"
        )

    # -----------------------------
    # Prevent Re-Award
    # -----------------------------

    if lead.status == "AWARDED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Lead has already been awarded"
        )

    # -----------------------------
    # Fetch Bid
    # -----------------------------

    bid_result = await db.execute(
        select(LeadBids).where(LeadBids.id == bid_id)
    )
    bid = bid_result.scalars().first()

    if not bid:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bid not found"
        )

    # -----------------------------
    # Validate Bid belongs to Lead
    # -----------------------------

    if bid.lead_id != UUID(str(lead_id)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bid does not belong to this lead"
        )

    # -----------------------------
    # Reset All Bids
    # -----------------------------

    all_bids = await db.execute(
        select(LeadBids).where(LeadBids.lead_id == lead_id)
    )

    for b in all_bids.scalars().all():
        b.is_winner = False
        b.status = "REJECTED"

    # -----------------------------
    # Mark Winner
    # -----------------------------

    bid.is_winner = True
    bid.status = "WON"
    bid.accepted_at = datetime.utcnow()

    # -----------------------------
    # Update Lead
    # -----------------------------

    lead.awarded_to_agent_id = bid.agent_user_id
    lead.awarded_at = datetime.utcnow()
    lead.status = "AWARDED"

    await db.commit()

    # -----------------------------
    # Sync Agent Metrics
    # -----------------------------

    await sync_agent_profile_metrics(db, bid.agent_user_id)

    # -----------------------------
    # Prevent Duplicate Commission
    # -----------------------------

    existing_commission = await db.execute(
        select(Commissions).where(
            Commissions.property_id == lead.id,
            Commissions.agent_user_id == bid.agent_user_id
        )
    )

    if not existing_commission.scalars().first():

        await create_commission_record(
            db=db,
            agent_id=bid.agent_user_id,
            buyer_id=lead.buyer_user_id,
            builder_id=None,
            property_id=lead.id,
            deal_value=deal_value
        )

    return bid


# =====================================================
# CANCEL BID
# =====================================================

async def cancel_bid(db: AsyncSession, bid_id, agent_id):

    result = await db.execute(
        select(LeadBids).where(
            LeadBids.id == bid_id,
            LeadBids.agent_user_id == agent_id
        )
    )

    bid = result.scalars().first()

    if not bid:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bid not found"
        )

    if bid.status == "WON":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Winning bid cannot be cancelled"
        )

    bid.status = "CANCELLED"

    await db.commit()

    return {"message": "Bid cancelled successfully"}