from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import SessionDep, CurrentUser
from app.schemas.lead import LeadCreate, LeadResponse
from app.schemas.bid import BidCreate, BidResponse
from app.schemas.message import MessageCreate, MessageResponse

from app.services.lead_service import LeadService
from app.services.bidding_service import BiddingService
from app.services.chat_service import ChatService

from app.models.users import UserType

router = APIRouter(prefix="/leads", tags=["Leads"])


# ============================
# 1. Submit Lead
# ============================
@router.post("/submit", response_model=LeadResponse)
async def submit_lead(
    lead_in: LeadCreate,
    db: SessionDep,
    current_user: Optional[CurrentUser] = None
):
    """
    Buyer submits lead.
    Can be anonymous or authenticated.
    """

    buyer_user_id = None

    if current_user:
        buyer_user_id = current_user.id

    return await LeadService.create_lead(
        db=db,
        lead_in=lead_in,
        buyer_user_id=buyer_user_id
    )


# ============================
# 2. Get OPEN Leads
# ============================
@router.get("/open", response_model=List[LeadResponse])
async def get_open_leads(
    db: SessionDep
):

    return await LeadService.get_open_leads(db)


# ============================
# 3. Get Single Lead
# ============================
@router.get("/{lead_id}", response_model=LeadResponse)
async def get_lead(
    lead_id: int,
    db: SessionDep
):

    lead = await LeadService.get_lead(db, lead_id)

    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found"
        )

    return lead


# ============================
# 4. Place Bid (Agent only)
# ============================
@router.post("/{lead_id}/bid", response_model=BidResponse)
async def place_bid(
    lead_id: int,
    bid_in: BidCreate,
    db: SessionDep,
    current_user: CurrentUser
):

    if current_user.user_type != UserType.AGENT.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only agents can place bids"
        )

    return await BiddingService.place_bid(
        db=db,
        lead_id=lead_id,
        agent_user_id=current_user.id,
        bid_in=bid_in
    )


# ============================
# 5. End Bidding (Admin)
# ============================
@router.post("/{lead_id}/end-bidding")
async def end_bidding(
    lead_id: int,
    db: SessionDep,
    current_user: CurrentUser
):

    if current_user.user_type != UserType.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )

    await BiddingService.end_bidding(db, lead_id)

    return {
        "status": "success",
        "message": "Bidding ended and winner selected"
    }


# ============================
# 6. Buyer selects winner
# ============================
@router.post("/{lead_id}/select/{bid_id}")
async def select_winning_bid(
    lead_id: int,
    bid_id: int,
    db: SessionDep,
    current_user: CurrentUser
):

    if current_user.user_type != UserType.BUYER.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only buyers can select winning bid"
        )

    await BiddingService.select_winner(
        db=db,
        lead_id=lead_id,
        bid_id=bid_id,
        buyer_user_id=current_user.id
    )

    return {
        "status": "success",
        "message": "Winner selected and contact unlocked"
    }


# ============================
# 7. Send Chat Message
# ============================
@router.post("/{lead_id}/chat", response_model=MessageResponse)
async def send_message(
    lead_id: int,
    message_in: MessageCreate,
    db: SessionDep,
    current_user: CurrentUser
):

    return await ChatService.send_message(
        db=db,
        lead_id=lead_id,
        sender_id=current_user.id,
        message_in=message_in
    )


# ============================
# 8. Get Chat History
# ============================
@router.get("/{lead_id}/chat", response_model=List[MessageResponse])
async def get_messages(
    lead_id: int,
    db: SessionDep,
    current_user: CurrentUser
):

    return await ChatService.get_messages(
        db=db,
        lead_id=lead_id,
        user_id=current_user.id
    )
