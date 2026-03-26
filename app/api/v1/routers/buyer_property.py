from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from datetime import datetime, timedelta
import uuid
import logging
import random
from typing import List, Optional, Dict, Any
from app.core.database import get_db
from app.models.users import User
from app.models.listing import PropertyListing, ListingStatus, ListingHistory
from app.services.buyer_service import BuyerService
from app.services.location_service import LocationService
from app.utils.security import get_current_user_optional
from app.schemas.buyer import (
    PropertyDetailResponse, VerificationReportCard,
    PriceIntelligence, LegalSummary, SellerInfo,
    PropertyHighlight, NearbyAmenity, PhotoGallery
)

router = APIRouter()
logger = logging.getLogger(__name__)

# ========== HELPER FUNCTION FOR TRACKING ==========

async def track_listing_action(
    db: AsyncSession,
    listing_id: uuid.UUID,
    action: str,
    user_id: Optional[uuid.UUID] = None,
    request: Optional[Request] = None,
    details: Optional[Dict[str, Any]] = None
):
    """Track user actions on listings"""
    history = ListingHistory(
        listing_id=listing_id,
        action=action,
        user_id=user_id,
        ip_address=request.client.host if request else None,
        user_agent=request.headers.get("user-agent") if request else None,
        details=details
    )
    db.add(history)
    await db.commit()

# ========== PHOTO GALLERY ==========

@router.get("/property/{listing_id}/gallery", response_model=PhotoGallery)
async def get_property_gallery(
    listing_id: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """Get photo gallery with 360° tour and videos"""
    result = await db.execute(
        select(PropertyListing).where(
            PropertyListing.id == listing_id,
            PropertyListing.status == ListingStatus.APPROVED.value
        )
    )
    listing = result.scalar_one_or_none()
    
    if not listing:
        raise HTTPException(status_code=404, detail="Property not found")
    
    # Track gallery view
    await track_listing_action(
        db, listing_id, "view_gallery",
        user_id=current_user.id if current_user else None,
        request=request
    )
    
    return BuyerService.get_photo_gallery(listing)


# ========== VERIFICATION REPORT CARD ==========

@router.get("/property/{listing_id}/verification", response_model=VerificationReportCard)
async def get_verification_report(
    listing_id: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """Get verification status and document completeness score"""
    result = await db.execute(
        select(PropertyListing).where(
            PropertyListing.id == listing_id,
            PropertyListing.status == ListingStatus.APPROVED.value
        )
    )
    listing = result.scalar_one_or_none()
    
    if not listing:
        raise HTTPException(status_code=404, detail="Property not found")
    
    # Track verification view
    await track_listing_action(
        db, listing_id, "view_verification",
        user_id=current_user.id if current_user else None,
        request=request
    )
    
    return BuyerService.get_verification_report(listing)


# ========== PRICE INTELLIGENCE ==========

@router.get("/property/{listing_id}/price-intelligence", response_model=PriceIntelligence)
async def get_price_intelligence(
    listing_id: uuid.UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get price analysis, trends, and EMI calculator"""
    result = await db.execute(
        select(PropertyListing).where(
            PropertyListing.id == listing_id,
            PropertyListing.status == ListingStatus.APPROVED.value
        )
    )
    listing = result.scalar_one_or_none()
    
    if not listing:
        raise HTTPException(status_code=404, detail="Property not found")
    
    return BuyerService.get_price_intelligence(listing)


@router.get("/property/{listing_id}/emi-calculator")
async def calculate_emi(
    listing_id: uuid.UUID,
    loan_amount: Optional[float] = Query(None, description="Loan amount (defaults to 80% of price)"),
    interest_rate: float = Query(8.5, description="Annual interest rate"),
    loan_tenure: int = Query(20, description="Loan tenure in years"),
    db: AsyncSession = Depends(get_db)
):
    """Calculate EMI for the property"""
    result = await db.execute(
        select(PropertyListing).where(
            PropertyListing.id == listing_id,
            PropertyListing.status == ListingStatus.APPROVED.value
        )
    )
    listing = result.scalar_one_or_none()
    
    if not listing:
        raise HTTPException(status_code=404, detail="Property not found")
    
    # Calculate EMI
    if not loan_amount:
        loan_amount = listing.expected_price * 0.8  # 80% LTV
    
    monthly_rate = interest_rate / (12 * 100)
    months = loan_tenure * 12
    
    if monthly_rate == 0:
        emi = loan_amount / months
    else:
        emi = loan_amount * monthly_rate * (pow(1 + monthly_rate, months)) / (pow(1 + monthly_rate, months) - 1)
    
    total_interest = (emi * months) - loan_amount
    total_payment = emi * months
    
    return {
        "property_price": listing.expected_price,
        "loan_amount": round(loan_amount, 2),
        "down_payment": round(listing.expected_price - loan_amount, 2),
        "interest_rate": interest_rate,
        "loan_tenure_years": loan_tenure,
        "emi": round(emi, 2),
        "total_interest": round(total_interest, 2),
        "total_payment": round(total_payment, 2),
        "emi_to_income_ratio": "28% (Estimated)",
        "affordability_score": random.randint(65, 95)  # Mock score
    }


# ========== LEGAL SUMMARY ==========

@router.get("/property/{listing_id}/legal-summary", response_model=LegalSummary)
async def get_legal_summary(
    listing_id: uuid.UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get legal details including survey number, encumbrance, tax status"""
    result = await db.execute(
        select(PropertyListing).where(
            PropertyListing.id == listing_id,
            PropertyListing.status == ListingStatus.APPROVED.value
        )
    )
    listing = result.scalar_one_or_none()
    
    if not listing:
        raise HTTPException(status_code=404, detail="Property not found")
    
    return BuyerService.get_legal_summary(listing)


# ========== SELLER INFORMATION ==========

@router.get("/property/{listing_id}/seller", response_model=SellerInfo)
async def get_seller_info(
    listing_id: uuid.UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get seller details with verification badge"""
    result = await db.execute(
        select(PropertyListing).where(
            PropertyListing.id == listing_id,
            PropertyListing.status == ListingStatus.APPROVED.value
        )
    )
    listing = result.scalar_one_or_none()
    
    if not listing:
        raise HTTPException(status_code=404, detail="Property not found")
    
    # For public view, hide sensitive info
    include_contact = False
    
    return await BuyerService.get_seller_info(db, listing.seller_id, include_contact)


# ========== NEARBY AMENITIES ==========

@router.get("/property/{listing_id}/nearby")
async def get_nearby_amenities(
    listing_id: uuid.UUID,
    radius: float = Query(2.0, description="Search radius in km"),
    db: AsyncSession = Depends(get_db)
):
    """Get nearby amenities with distances"""
    result = await db.execute(
        select(PropertyListing).where(
            PropertyListing.id == listing_id,
            PropertyListing.status == ListingStatus.APPROVED.value
        )
    )
    listing = result.scalar_one_or_none()
    
    if not listing:
        raise HTTPException(status_code=404, detail="Property not found")
    
    if not listing.latitude or not listing.longitude:
        return {
            "error": "Location coordinates not available",
            "amenities": []
        }
    
    amenities = BuyerService.get_nearby_amenities(
        listing.latitude, 
        listing.longitude, 
        radius
    )
    
    return {
        "property_location": {
            "latitude": listing.latitude,
            "longitude": listing.longitude,
            "address": listing.address
        },
        "search_radius_km": radius,
        "amenities": amenities
    }


# ========== PRICE TRENDS ==========

@router.get("/property/{listing_id}/price-trends")
async def get_price_trends(
    listing_id: uuid.UUID,
    months: int = Query(6, description="Number of months for trend"),
    db: AsyncSession = Depends(get_db)
):
    """Get price trend graph data"""
    result = await db.execute(
        select(PropertyListing).where(
            PropertyListing.id == listing_id,
            PropertyListing.status == ListingStatus.APPROVED.value
        )
    )
    listing = result.scalar_one_or_none()
    
    if not listing:
        raise HTTPException(status_code=404, detail="Property not found")
    
    # Generate mock trend data
    trends = BuyerService.generate_price_trends(
        listing.expected_price,
        listing.village,
        months
    )
    
    return trends


# ========== SIMILAR PROPERTIES ==========

@router.get("/property/{listing_id}/similar")
async def get_similar_properties(
    listing_id: uuid.UUID,
    limit: int = Query(5, ge=1, le=20),
    db: AsyncSession = Depends(get_db)
):
    """Get similar properties in the same area"""
    result = await db.execute(
        select(PropertyListing).where(
            PropertyListing.id == listing_id,
            PropertyListing.status == ListingStatus.APPROVED.value
        )
    )
    listing = result.scalar_one_or_none()
    
    if not listing:
        raise HTTPException(status_code=404, detail="Property not found")
    
    similar = await BuyerService.get_similar_properties(
        db, 
        listing, 
        limit
    )
    
    return {
        "current_property": str(listing_id),
        "similar_properties": similar
    }


# ========== DOWNLOAD FULL REPORT (PAID) ==========

@router.post("/property/{listing_id}/download-report")
async def download_full_report(
    listing_id: uuid.UUID,
    payment_method: str = Query(..., description="Payment method"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_optional)
):
    """Download comprehensive property report (paid feature)"""
    
    # Check if user is logged in
    if not current_user:
        raise HTTPException(
            status_code=401,
            detail="Please login to download reports"
        )
    
    result = await db.execute(
        select(PropertyListing).where(
            PropertyListing.id == listing_id,
            PropertyListing.status == ListingStatus.APPROVED.value
        )
    )
    listing = result.scalar_one_or_none()
    
    if not listing:
        raise HTTPException(status_code=404, detail="Property not found")
    
    # Mock payment processing
    report_cost = 99  # ₹99
    
    # In production, integrate with payment gateway
    payment_successful = True
    
    if not payment_successful:
        raise HTTPException(status_code=402, detail="Payment failed")
    
    # Generate report
    report = await BuyerService.generate_full_report(db, listing, current_user)
    
    return {
        "success": True,
        "message": "Report generated successfully",
        "cost": report_cost,
        "report": report,
        "download_url": f"/api/v1/buyer/property/{listing_id}/report.pdf",
        "valid_until": (datetime.utcnow() + timedelta(days=7)).isoformat()
    }


# ========== CONTACT SELLER ==========

@router.post("/property/{listing_id}/contact")
async def contact_seller(
    listing_id: uuid.UUID,
    message: str = Query(..., description="Your message to seller"),
    name: str = Query(..., description="Your name"),
    phone: str = Query(..., description="Your phone number"),
    email: Optional[str] = Query(None, description="Your email"),
    request: Request = None,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """Contact seller about the property"""
    
    result = await db.execute(
        select(PropertyListing).where(
            PropertyListing.id == listing_id,
            PropertyListing.status == ListingStatus.APPROVED.value
        )
    )
    listing = result.scalar_one_or_none()
    
    if not listing:
        raise HTTPException(status_code=404, detail="Property not found")
    
    # Track contact action
    await track_listing_action(
        db, listing_id, "contact_seller",
        user_id=current_user.id if current_user else None,
        request=request,
        details={
            "buyer_name": name,
            "buyer_phone": phone,
            "message_preview": message[:100]
        }
    )
    
    # Get seller info
    seller_result = await db.execute(
        select(User).where(User.id == listing.seller_id)
    )
    seller = seller_result.scalar_one_or_none()
    
    if not seller:
        raise HTTPException(status_code=404, detail="Seller not found")
    
    # Send email/SMS to seller
    try:
        # In production, send actual notification
        logger.info(f"Contact request for property {listing_id}")
        logger.info(f"From: {name} ({phone})")
        logger.info(f"Message: {message}")
        logger.info(f"To seller: {seller.email}")
    except Exception as e:
        logger.error(f"Failed to send contact notification: {e}")
    
    return {
        "success": True,
        "message": "Your inquiry has been sent to the seller",
        "seller_name": seller.full_name or "Property Owner",
        "seller_response_time": "Usually responds within 2 hours",
        "next_steps": [
            "Seller will contact you shortly",
            "You can also chat with seller in real-time",
            "Schedule a visit once seller responds"
        ]
    }


# ========== SCHEDULE VISIT ==========

@router.post("/property/{listing_id}/schedule-visit")
async def schedule_visit(
    listing_id: uuid.UUID,
    visit_date: str = Query(..., description="Preferred date (YYYY-MM-DD)"),
    visit_time: str = Query(..., description="Preferred time slot"),
    name: str = Query(..., description="Your name"),
    phone: str = Query(..., description="Your phone number"),
    notes: Optional[str] = Query(None, description="Additional notes"),
    request: Request = None,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """Schedule a site visit"""
    
    result = await db.execute(
        select(PropertyListing).where(
            PropertyListing.id == listing_id,
            PropertyListing.status == ListingStatus.APPROVED.value
        )
    )
    listing = result.scalar_one_or_none()
    
    if not listing:
        raise HTTPException(status_code=404, detail="Property not found")
    
    # Track visit scheduling
    await track_listing_action(
        db, listing_id, "schedule_visit",
        user_id=current_user.id if current_user else None,
        request=request,
        details={
            "visitor_name": name,
            "visitor_phone": phone,
            "visit_date": visit_date,
            "visit_time": visit_time,
            "notes": notes
        }
    )
    
    # Validate date
    try:
        visit_datetime = datetime.strptime(f"{visit_date} {visit_time}", "%Y-%m-%d %H:%M")
        if visit_datetime < datetime.utcnow():
            raise ValueError("Past date")
    except:
        raise HTTPException(status_code=400, detail="Invalid date/time format")
    
    # Get seller info for response
    seller_result = await db.execute(
        select(User).where(User.id == listing.seller_id)
    )
    seller = seller_result.scalar_one_or_none()
    
    # In production, save to database and notify seller
    visit_id = str(uuid.uuid4())[:8]
    
    return {
        "success": True,
        "message": "Visit scheduled successfully",
        "visit_id": visit_id,
        "property_id": str(listing_id),
        "scheduled_for": f"{visit_date} at {visit_time}",
        "seller_name": seller.full_name if seller else "Property Owner",
        "seller_phone": "Will be shared upon confirmation",
        "instructions": [
            "Seller will confirm your visit shortly",
            "Please arrive 10 minutes early",
            "Carry ID proof for verification",
            "Contact support if you need to reschedule"
        ],
        "confirmation_sent": True
    }


# ========== SAVE/FAVORITE PROPERTY ==========

@router.post("/property/{listing_id}/save")
async def save_property(
    listing_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_optional)
):
    """Save property to favorites (requires login)"""
    
    if not current_user:
        raise HTTPException(
            status_code=401,
            detail="Please login to save properties"
        )
    
    result = await db.execute(
        select(PropertyListing).where(
            PropertyListing.id == listing_id,
            PropertyListing.status == ListingStatus.APPROVED.value
        )
    )
    listing = result.scalar_one_or_none()
    
    if not listing:
        raise HTTPException(status_code=404, detail="Property not found")
    
    # In production, save to user's favorites table
    # For now, mock success
    
    return {
        "success": True,
        "message": "Property saved to your favorites",
        "property_id": str(listing_id)
    }


# ========== REPORT PROPERTY ==========

@router.post("/property/{listing_id}/report")
async def report_property(
    listing_id: uuid.UUID,
    reason: str = Query(..., description="Reason for reporting"),
    description: Optional[str] = Query(None, description="Additional details"),
    db: AsyncSession = Depends(get_db)
):
    """Report a property for inappropriate content or fraud"""
    
    result = await db.execute(
        select(PropertyListing).where(
            PropertyListing.id == listing_id
        )
    )
    listing = result.scalar_one_or_none()
    
    if not listing:
        raise HTTPException(status_code=404, detail="Property not found")
    
    # In production, save report to database
    report_id = str(uuid.uuid4())[:8]
    
    # Notify admins
    logger.warning(f"Property {listing_id} reported: {reason}")
    
    return {
        "success": True,
        "message": "Thank you for your report. Our team will review it within 24 hours.",
        "report_id": report_id,
        "next_steps": [
            "Our moderation team will review the listing",
            "You'll receive an update via email",
            "If urgent, contact support"
        ]
    }