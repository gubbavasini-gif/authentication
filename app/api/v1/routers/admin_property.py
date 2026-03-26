from fastapi import APIRouter, Depends, HTTPException, status, Query, Body
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from datetime import datetime, timedelta
import uuid
import logging
from typing import List, Optional, Dict, Any
from app.core.database import get_db
from app.models.users import User, AccountStatus
from app.models.listing import PropertyListing, ListingStatus, VerificationStatus
from app.services.email_service import EmailService
from app.utils.security import get_current_user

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


# ========== GET ALL PROPERTY LISTINGS ==========

@router.get("/properties")
async def get_all_properties(
    status: Optional[str] = Query(None, description="Filter by status: pending/approved/rejected"),
    property_category: Optional[str] = Query(None, description="Filter by property type"),
    seller_id: Optional[uuid.UUID] = Query(None, description="Filter by seller"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Get all property listings with filters (Admin only)"""
    
    query = select(PropertyListing)
    
    if status:
        query = query.where(PropertyListing.status == status)
    
    if property_category:
        query = query.where(PropertyListing.property_category == property_category)
    
    if seller_id:
        query = query.where(PropertyListing.seller_id == seller_id)
    
    # Get total count
    count_query = select(func.count()).select_from(PropertyListing)
    if status:
        count_query = count_query.where(PropertyListing.status == status)
    if property_category:
        count_query = count_query.where(PropertyListing.property_category == property_category)
    if seller_id:
        count_query = count_query.where(PropertyListing.seller_id == seller_id)
    
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    # Get paginated results
    query = query.order_by(PropertyListing.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    listings = result.scalars().all()
    
    # Enrich with seller info
    enriched_listings = []
    for listing in listings:
        seller_result = await db.execute(
            select(User).where(User.id == listing.seller_id)
        )
        seller = seller_result.scalar_one_or_none()
        
        enriched_listings.append({
            "id": listing.id,
            "seller": {
                "id": seller.id if seller else None,
                "name": seller.full_name if seller else "Unknown",
                "email": seller.email if seller else "Unknown",
                "phone": seller.phone if seller else "Unknown",
                "verified": seller.is_email_verified and seller.is_phone_verified if seller else False
            },
            "property_category": listing.property_category,
            "property_subtype": listing.property_subtype,
            "location": {
                "address": listing.address,
                "village": listing.village,
                "mandal": listing.mandal,
                "district": listing.district,
                "pincode": listing.pincode
            },
            "survey_number": listing.survey_number,
            "area_acres": listing.total_area_acres,
            "area_sqft": listing.total_area_sqft,
            "expected_price": listing.expected_price,
            "price_per_acre": listing.price_per_acre,
            "documents": listing.legal_documents,
            "photos_count": len(listing.photos) if listing.photos else 0,
            "status": listing.status,
            "verification_status": listing.verification_status,
            "created_at": listing.created_at,
            "verified_at": listing.verified_at,
            "rejection_reason": listing.rejection_reason
        })
    
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "listings": enriched_listings
    }


# ========== GET PROPERTY STATISTICS ==========

@router.get("/properties/statistics")
async def get_property_statistics(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Get property statistics for admin dashboard"""
    
    # Overall counts
    total_result = await db.execute(select(func.count()).select_from(PropertyListing))
    total = total_result.scalar()
    
    pending_result = await db.execute(
        select(func.count()).select_from(PropertyListing).where(
            PropertyListing.status == ListingStatus.UNDER_REVIEW.value
        )
    )
    pending = pending_result.scalar()
    
    approved_result = await db.execute(
        select(func.count()).select_from(PropertyListing).where(
            PropertyListing.status == ListingStatus.APPROVED.value
        )
    )
    approved = approved_result.scalar()
    
    rejected_result = await db.execute(
        select(func.count()).select_from(PropertyListing).where(
            PropertyListing.status == ListingStatus.REJECTED.value
        )
    )
    rejected = rejected_result.scalar()
    
    draft_result = await db.execute(
        select(func.count()).select_from(PropertyListing).where(
            PropertyListing.status == ListingStatus.DRAFT.value
        )
    )
    draft = draft_result.scalar()
    
    # By property type
    land_count_result = await db.execute(
        select(func.count()).select_from(PropertyListing).where(
            PropertyListing.property_category.in_(["land", "agricultural"])
        )
    )
    land_count = land_count_result.scalar()
    
    # Recent activity (last 7 days)
    last_week = datetime.utcnow() - timedelta(days=7)
    new_this_week_result = await db.execute(
        select(func.count()).select_from(PropertyListing).where(
            PropertyListing.created_at >= last_week
        )
    )
    new_this_week = new_this_week_result.scalar()
    
    pending_this_week_result = await db.execute(
        select(func.count()).select_from(PropertyListing).where(
            PropertyListing.status == ListingStatus.UNDER_REVIEW.value,
            PropertyListing.submitted_at >= last_week
        )
    )
    pending_this_week = pending_this_week_result.scalar()
    
    # Documents pending
    listings_with_docs_result = await db.execute(
        select(func.count()).select_from(PropertyListing).where(
            PropertyListing.legal_documents.isnot(None)
        )
    )
    listings_with_docs = listings_with_docs_result.scalar()
    
    return {
        "overall": {
            "total": total,
            "pending": pending,
            "approved": approved,
            "rejected": rejected,
            "draft": draft
        },
        "by_type": {
            "land": land_count,
            "other": total - land_count
        },
        "recent": {
            "new_this_week": new_this_week,
            "pending_this_week": pending_this_week
        },
        "documents": {
            "with_documents": listings_with_docs,
            "without_documents": total - listings_with_docs
        },
        "approval_rate": round((approved / total * 100), 2) if total > 0 else 0
    }


# ========== GET PENDING PROPERTIES ==========

@router.get("/properties/pending")
async def get_pending_properties(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Get all properties pending verification (Admin only)"""
    
    query = select(PropertyListing).where(
        PropertyListing.status == ListingStatus.UNDER_REVIEW.value
    )
    
    # Get total count
    count_query = select(func.count()).select_from(PropertyListing).where(
        PropertyListing.status == ListingStatus.UNDER_REVIEW.value
    )
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    # Get paginated results
    query = query.order_by(PropertyListing.submitted_at.asc()).offset(skip).limit(limit)
    result = await db.execute(query)
    listings = result.scalars().all()
    
    # Enrich with seller info
    enriched_listings = []
    for listing in listings:
        seller_result = await db.execute(
            select(User).where(User.id == listing.seller_id)
        )
        seller = seller_result.scalar_one_or_none()
        
        # Check document completeness
        docs = listing.legal_documents or {}
        documents_status = {
            "sale_deed": "sale_deed_url" in docs,
            "encumbrance": "encumbrance_url" in docs,
            "tax_receipts": len(docs.get("tax_receipt_urls", [])) > 0
        }
        
        if listing.property_category == "agricultural":
            documents_status["pattadar"] = "pattadar_url" in docs
        
        enriched_listings.append({
            "id": listing.id,
            "seller": {
                "name": seller.full_name if seller else "Unknown",
                "email": seller.email if seller else "Unknown",
                "phone": seller.phone if seller else "Unknown"
            },
            "property_category": listing.property_category,
            "village": listing.village,
            "district": listing.district,
            "survey_number": listing.survey_number,
            "area_acres": listing.total_area_acres,
            "expected_price": listing.expected_price,
            "submitted_at": listing.submitted_at,
            "documents_status": documents_status,
            "photos_count": len(listing.photos) if listing.photos else 0
        })
    
    return {
        "total": total,
        "pending_count": total,
        "listings": enriched_listings
    }


@router.get("/properties/search")
async def search_properties(
    query: str = Query(..., min_length=2),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Search properties by survey number, location, or seller details"""
    
    # Search by survey number
    survey_results = await db.execute(
        select(PropertyListing).where(
            PropertyListing.survey_number.ilike(f"%{query}%")
        )
    )
    survey_listings = survey_results.scalars().all()
    
    # Search by location
    location_results = await db.execute(
        select(PropertyListing).where(
            (PropertyListing.village.ilike(f"%{query}%")) |
            (PropertyListing.mandal.ilike(f"%{query}%")) |
            (PropertyListing.district.ilike(f"%{query}%"))
        )
    )
    location_listings = location_results.scalars().all()
    
    # Search by seller (need to join with users)
    sellers_result = await db.execute(
        select(User).where(
            (User.full_name.ilike(f"%{query}%")) |
            (User.email.ilike(f"%{query}%")) |
            (User.phone.ilike(f"%{query}%"))
        )
    )
    sellers = sellers_result.scalars().all()
    
    seller_ids = [s.id for s in sellers]
    seller_results = []
    if seller_ids:
        seller_results_db = await db.execute(
            select(PropertyListing).where(
                PropertyListing.seller_id.in_(seller_ids)
            )
        )
        seller_results = seller_results_db.scalars().all()
    
    # Combine unique results
    seen = set()
    combined = []
    
    for listing in survey_listings + location_listings + seller_results:
        if listing.id not in seen:
            seen.add(listing.id)
            seller_result = await db.execute(
                select(User).where(User.id == listing.seller_id)
            )
            seller = seller_result.scalar_one_or_none()
            combined.append({
                "id": listing.id,
                "seller_name": seller.full_name if seller else "Unknown",
                "seller_email": seller.email if seller else "Unknown",
                "property_category": listing.property_category,
                "village": listing.village,
                "district": listing.district,
                "survey_number": listing.survey_number,
                "area_acres": listing.total_area_acres,
                "expected_price": listing.expected_price,
                "status": listing.status,
                "submitted_at": listing.submitted_at
            })
    
    return {
        "query": query,
        "total_results": len(combined),
        "results": combined
    }



# ========== GET PROPERTY DETAILS ==========

@router.get("/properties/{property_id}")
async def get_property_details(
    property_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Get detailed property information for admin review"""
    
    result = await db.execute(
        select(PropertyListing).where(PropertyListing.id == property_id)
    )
    listing = result.scalar_one_or_none()
    
    if not listing:
        raise HTTPException(404, "Property not found")
    
    seller_result = await db.execute(
        select(User).where(User.id == listing.seller_id)
    )
    seller = seller_result.scalar_one_or_none()
    
    # Format documents
    documents = {}
    if listing.legal_documents:
        docs = listing.legal_documents
        for key, value in docs.items():
            documents[key] = value
    
    # Format media
    photos = listing.photos or []
    floor_plans = listing.floor_plans or []
    
    return {
        "property": {
            "id": listing.id,
            "property_category": listing.property_category,
            "property_subtype": listing.property_subtype,
            "status": listing.status,
            "verification_status": listing.verification_status,
            "created_at": listing.created_at,
            "submitted_at": listing.submitted_at
        },
        "seller": {
            "id": seller.id if seller else None,
            "name": seller.full_name if seller else "Unknown",
            "email": seller.email if seller else "Unknown",
            "phone": seller.phone if seller else "Unknown",
            "verified": seller.is_email_verified and seller.is_phone_verified if seller else False
        },
        "location": {
            "latitude": listing.latitude,
            "longitude": listing.longitude,
            "address": listing.address,
            "village": listing.village,
            "mandal": listing.mandal,
            "district": listing.district,
            "state": listing.state,
            "pincode": listing.pincode,
            "landmark": listing.landmark,
            "zone_type": listing.zone_type
        },
        "land_details": {
            "survey_number": listing.survey_number,
            "sub_survey_number": listing.sub_survey_number,
            "total_area_acres": listing.total_area_acres,
            "total_area_sqft": listing.total_area_sqft,
            "land_use": listing.land_use,
            "soil_type": listing.soil_type,
            "water_availability": listing.water_availability,
            "road_access": listing.road_access,
            "road_width": listing.road_width,
            "is_corner_plot": listing.is_corner_plot,
            "amenities": listing.amenities
        },
        "pricing": {
            "expected_price": listing.expected_price,
            "price_per_acre": listing.price_per_acre,
            "is_negotiable": listing.is_negotiable,
            "payment_terms": listing.payment_terms,
            "possession_status": listing.possession_status,
            "possession_date": listing.possession_date
        },
        "documents": documents,
        "media": {
            "photos": photos,
            "photos_count": len(photos),
            "floor_plans": floor_plans,
            "floor_plans_count": len(floor_plans)
        },
        "rejection_reason": listing.rejection_reason,
        "verified_at": listing.verified_at,
        "verified_by": listing.verified_by
    }


# ========== APPROVE PROPERTY ==========

@router.post("/admin/properties/{property_id}/approve")
async def approve_property(
    property_id: uuid.UUID,
    notes: Optional[str] = Body(None, embed=True),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Approve a property listing (Admin only)"""
    
    result = await db.execute(
        select(PropertyListing).where(PropertyListing.id == property_id)
    )
    listing = result.scalar_one_or_none()
    
    if not listing:
        raise HTTPException(404, "Property not found")
    
    if listing.status == ListingStatus.APPROVED.value:
        raise HTTPException(400, "Property is already approved")
    
    seller_result = await db.execute(
        select(User).where(User.id == listing.seller_id)
    )
    seller = seller_result.scalar_one_or_none()
    if not seller:
        raise HTTPException(404, "Seller not found")
    
    # Update listing status to APPROVED
    listing.status = ListingStatus.APPROVED.value
    listing.verification_status = VerificationStatus.VERIFIED.value
    listing.verified_at = datetime.utcnow()
    listing.verified_by = admin.id
    listing.rejection_reason = None
    listing.published_at = datetime.utcnow()  # Mark as published
    
    await db.commit()
    
    # Send email notification to seller
    try:
        await email_service.send_property_approved_email(
            to_email=seller.email,
            user_name=seller.full_name or "Seller",
            property_id=str(property_id)[:8],
            property_location=f"{listing.village}, {listing.district}"
        )
        logger.info(f"Approval email sent to {seller.email}")
    except Exception as e:
        logger.error(f"Failed to send approval email: {e}")
    
    return {
        "success": True,
        "message": "Property approved successfully",
        "property_id": str(property_id),
        "seller_email": seller.email,
        "approved_at": listing.verified_at,
        "notes": notes
    }


# ========== REJECT PROPERTY ==========

@router.post("/properties/{property_id}/reject")
async def reject_property(
    property_id: uuid.UUID,
    reason: str = Body(..., embed=True, description="Rejection reason"),
    additional_notes: Optional[str] = Body(None, embed=True),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Reject a property listing with reason (Admin only)"""
    
    if not reason or len(reason.strip()) < 5:
        raise HTTPException(400, "Rejection reason must be at least 5 characters")
    
    result = await db.execute(
        select(PropertyListing).where(PropertyListing.id == property_id)
    )
    listing = result.scalar_one_or_none()
    
    if not listing:
        raise HTTPException(404, "Property not found")
    
    if listing.status == ListingStatus.REJECTED.value:
        raise HTTPException(400, "Property is already rejected")
    
    seller_result = await db.execute(
        select(User).where(User.id == listing.seller_id)
    )
    seller = seller_result.scalar_one_or_none()
    if not seller:
        raise HTTPException(404, "Seller not found")
    
    # Update listing status
    listing.status = ListingStatus.REJECTED.value
    listing.verification_status = VerificationStatus.REJECTED.value
    listing.verified_at = datetime.utcnow()
    listing.verified_by = admin.id
    listing.rejection_reason = reason
    
    await db.commit()
    
    # Send email notification to seller
    try:
        full_reason = reason
        if additional_notes:
            full_reason += f"\n\nAdditional Notes: {additional_notes}"
        
        await email_service.send_property_rejected_email(
            to_email=seller.email,
            user_name=seller.full_name or "Seller",
            property_id=str(property_id)[:8],
            property_location=f"{listing.village}, {listing.district}",
            reason=full_reason
        )
        logger.info(f"Rejection email sent to {seller.email}")
    except Exception as e:
        logger.error(f"Failed to send rejection email: {e}")
    
    return {
        "success": True,
        "message": "Property rejected",
        "property_id": str(property_id),
        "seller_email": seller.email,
        "rejected_at": listing.verified_at,
        "reason": reason,
        "additional_notes": additional_notes
    }



# ========== DELETE PROPERTY ==========

@router.delete("/properties/{property_id}")
async def delete_property(
    property_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Delete a property listing (Admin only)"""
    
    result = await db.execute(
        select(PropertyListing).where(PropertyListing.id == property_id)
    )
    listing = result.scalar_one_or_none()
    
    if not listing:
        raise HTTPException(404, "Property not found")
    
    await db.delete(listing)
    await db.commit()
    
    return {
        "success": True,
        "message": "Property deleted successfully"
    }