from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.database import get_db
from app.utils.security import get_current_user
from app.models.users import User

from app.schemas.lead_bids import LeadBidCreateSchema
from app.services.lead_bid_service import (
    place_bid,
    get_agent_bids,
    select_winning_bid
)

router = APIRouter(prefix="/lead-bids", tags=["Lead Bidding"])


# ---------------------------------------------------
# AGENT AND ADMIN ROLE CHECK
# ---------------------------------------------------

async def get_current_agent(
    current_user: User = Depends(get_current_user)
):

    if current_user.user_type != "agent":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only agents can access this resource"
        )

    return current_user

async def get_current_admin(
    current_user: User = Depends(get_current_user)
):
    if current_user.user_type != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can access this resource"
        )
    return current_user

# ---------------------------------------------------
# CREATE BID (AGENT ONLY)
# ---------------------------------------------------

@router.post("/")
async def create_bid(
    data: LeadBidCreateSchema,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_agent)
):

    bid = await place_bid(db, current_user.id, data)

    if not bid:
        raise HTTPException(status_code=404, detail="Lead not found")

    return bid


# ---------------------------------------------------
# MY BIDS (AGENT ONLY)
# ---------------------------------------------------

@router.get("/me")
async def my_bids(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_agent)
):

    return await get_agent_bids(db, current_user.id)




@router.post("/{lead_id}/select/{bid_id}")
async def choose_winner(
    lead_id: UUID,
    bid_id: UUID,
    deal_value: float,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):

    return await select_winning_bid(db, lead_id, bid_id, deal_value)