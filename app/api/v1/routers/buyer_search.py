from fastapi import APIRouter, Depends, HTTPException, status, Query, Body
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from datetime import datetime
import uuid
import logging
from typing import List, Optional, Dict, Any
from app.core.database import get_db
from app.models.users import User
from app.models.listing import PropertyListing, ListingStatus
from app.services.buyer_search_service import BuyerSearchService
from app.utils.security import get_current_user_optional, get_current_user
from app.schemas.buyer_search import (
    BuyerSearchRequest, SearchResult, PropertyCard,
    MapMarker, PriceHeatmapPoint, SavedSearchResponse,
    CompareProperty, ViewType, SortBy
)

router = APIRouter()
logger = logging.getLogger(__name__)

# ========== MAIN SEARCH ENDPOINT ==========

@router.post("/search")
async def search_properties_for_buyers(
    search_request: BuyerSearchRequest,
    db: AsyncSession = Depends(get_db)  # Changed to AsyncSession
):
    """Search properties - ONLY shows APPROVED listings"""
    
    # Build the base query
    query = select(PropertyListing).where(
        PropertyListing.status == ListingStatus.APPROVED.value
    )
    
    # Apply search filters
    if search_request.location:
        query = query.where(
            (PropertyListing.village.ilike(f"%{search_request.location}%")) |
            (PropertyListing.district.ilike(f"%{search_request.location}%"))
        )
    
    if search_request.min_price:
        query = query.where(PropertyListing.expected_price >= search_request.min_price)
    
    if search_request.max_price:
        query = query.where(PropertyListing.expected_price <= search_request.max_price)
    
    # Use min_area_sqft instead of min_area_acres since that's in your model
    if search_request.min_area_sqft:
        # If your database stores area in acres, convert sqft to acres
        min_area_acres = search_request.min_area_sqft / 43560  # 1 acre = 43560 sqft
        query = query.where(PropertyListing.total_area_acres >= min_area_acres)
    
    # If you want to add max area filter as well
    if search_request.max_area_sqft:
        max_area_acres = search_request.max_area_sqft / 43560
        query = query.where(PropertyListing.total_area_acres <= max_area_acres)
    
    # Get total count before pagination
    count_query = select(func.count()).select_from(PropertyListing).where(
        PropertyListing.status == ListingStatus.APPROVED.value
    )
    if search_request.location:
        count_query = count_query.where(
            (PropertyListing.village.ilike(f"%{search_request.location}%")) |
            (PropertyListing.district.ilike(f"%{search_request.location}%"))
        )
    if search_request.min_price:
        count_query = count_query.where(PropertyListing.expected_price >= search_request.min_price)
    if search_request.max_price:
        count_query = count_query.where(PropertyListing.expected_price <= search_request.max_price)
    if search_request.min_area_sqft:
        min_area_acres = search_request.min_area_sqft / 43560
        count_query = count_query.where(PropertyListing.total_area_acres >= min_area_acres)
    if search_request.max_area_sqft:
        max_area_acres = search_request.max_area_sqft / 43560
        count_query = count_query.where(PropertyListing.total_area_acres <= max_area_acres)
    
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    # Calculate skip/offset from page and page_size
    skip = (search_request.page - 1) * search_request.page_size
    
    # Apply pagination
    query = query.offset(skip).limit(search_request.page_size)
    result = await db.execute(query)
    properties = result.scalars().all()
    
    # Calculate total pages
    total_pages = (total + search_request.page_size - 1) // search_request.page_size
    
    # Build response with seller names
    property_list = []
    for p in properties:
        seller_result = await db.execute(
            select(User).where(User.id == p.seller_id)
        )
        seller = seller_result.scalar_one_or_none()
        
        property_list.append({
            "id": p.id,
            "title": f"{p.property_category} land in {p.village}",
            "location": f"{p.village}, {p.district}",
            "area_acres": p.total_area_acres,
            "area_sqft": p.total_area_acres * 43560 if p.total_area_acres else None,
            "price": p.expected_price,
            "price_per_acre": p.price_per_acre,
            "seller_name": seller.full_name if seller else "Unknown",
            "images": p.photos[0] if p.photos else None,
            "submitted_at": p.published_at
        })
    
    return {
        "total": total,
        "page": search_request.page,
        "page_size": search_request.page_size,
        "total_pages": total_pages,
        "properties": property_list
    }

# ========== QUICK SEARCH ==========

@router.get("/quick-search", response_model=List[PropertyCard])
async def quick_search(
    q: str = Query(..., min_length=2, description="Search query"),
    limit: int = Query(10, ge=1, le=50),
    db: AsyncSession = Depends(get_db)  # Changed to AsyncSession
):
    """
    Quick search for autocomplete and suggestions
    """
    # Simple search - in production, use Elasticsearch
    result = await db.execute(
        select(PropertyListing).where(
            PropertyListing.status == ListingStatus.APPROVED.value,
            or_(
                PropertyListing.address.ilike(f"%{q}%"),
                PropertyListing.village.ilike(f"%{q}%"),
                PropertyListing.mandal.ilike(f"%{q}%"),
                PropertyListing.district.ilike(f"%{q}%"),
                PropertyListing.landmark.ilike(f"%{q}%")
            )
        ).limit(limit)
    )
    properties = result.scalars().all()
    
    # Note: You'll need to make create_property_card async as well
    return [await BuyerSearchService.create_property_card(p, db) for p in properties]

# ========== SAVED SEARCHES ==========

@router.post("/searches/save", response_model=SavedSearchResponse)
async def save_search(
    name: str = Query(..., description="Search name"),
    criteria: Dict[str, Any] = Body(...),
    enable_alert: bool = Query(True, description="Enable email alerts"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)  # Changed to AsyncSession
):
    """
    Save a search for future use
    """
    saved = await BuyerSearchService.save_search(  # Added await
        db, current_user.id, name, criteria, enable_alert
    )
    
    return SavedSearchResponse(
        id=saved["id"],
        name=saved["name"],
        criteria=saved["criteria"],
        alert_enabled=saved["alert_enabled"],
        created_at=saved["created_at"]
    )

@router.get("/searches", response_model=List[SavedSearchResponse])
async def get_saved_searches(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)  # Changed to AsyncSession
):
    """
    Get user's saved searches
    """
    searches = await BuyerSearchService.get_saved_searches(db, current_user.id)  # Added await
    
    return [
        SavedSearchResponse(
            id=s["id"],
            name=s["name"],
            criteria=s["criteria"],
            alert_enabled=s["alert_enabled"],
            created_at=s["created_at"],
            last_used=s.get("last_used")
        )
        for s in searches
    ]

@router.delete("/searches/{search_id}")
async def delete_saved_search(
    search_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)  # Changed to AsyncSession
):
    """
    Delete a saved search
    """
    # In production, delete from database
    # You'll need to implement this in BuyerSearchService as async
    logger.info(f"Deleting search {search_id} for user {current_user.id}")
    
    return {
        "success": True,
        "message": "Search deleted successfully"
    }

# ========== FAVORITE PROPERTIES ==========

@router.post("/favorites/{property_id}")
async def add_to_favorites(
    property_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)  # Changed to AsyncSession
):
    """
    Add property to favorites
    """
    # Check if property exists
    result = await db.execute(
        select(PropertyListing).where(
            PropertyListing.id == property_id,
            PropertyListing.status == ListingStatus.APPROVED.value
        )
    )
    property = result.scalar_one_or_none()
    
    if not property:
        raise HTTPException(status_code=404, detail="Property not found")
    
    # In production, save to user_favorites table
    logger.info(f"Property {property_id} added to favorites for user {current_user.id}")
    
    return {
        "success": True,
        "message": "Property added to favorites"
    }

@router.delete("/favorites/{property_id}")
async def remove_from_favorites(
    property_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)  # Changed to AsyncSession
):
    """
    Remove property from favorites
    """
    logger.info(f"Property {property_id} removed from favorites for user {current_user.id}")
    
    return {
        "success": True,
        "message": "Property removed from favorites"
    }

@router.get("/favorites", response_model=List[PropertyCard])
async def get_favorites(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)  # Changed to AsyncSession
):
    """
    Get user's favorite properties
    """
    # In production, query from user_favorites table
    # For now, return random properties
    result = await db.execute(
        select(PropertyListing).where(
            PropertyListing.status == ListingStatus.APPROVED.value
        ).limit(10)
    )
    properties = result.scalars().all()
    
    return [await BuyerSearchService.create_property_card(p, db) for p in properties]

# ========== COMPARE PROPERTIES ==========

@router.post("/compare", response_model=List[CompareProperty])
async def compare_properties(
    property_ids: List[uuid.UUID] = Body(..., max_items=5),
    db: AsyncSession = Depends(get_db)  # Changed to AsyncSession
):
    """
    Compare up to 5 properties side by side
    """
    if len(property_ids) > 5:
        raise HTTPException(
            status_code=400,
            detail="Cannot compare more than 5 properties"
        )
    
    comparisons = await BuyerSearchService.compare_properties(db, property_ids)  # Added await
    
    return comparisons

# ========== LOCATION SUGGESTIONS ==========

@router.get("/location-suggestions")
async def location_suggestions(
    query: str = Query(..., min_length=2),
    db: AsyncSession = Depends(get_db)  # Changed to AsyncSession
):
    """
    Get location suggestions for search
    """
    # Get unique locations from database
    result = await db.execute(
        select(
            PropertyListing.village,
            PropertyListing.mandal,
            PropertyListing.district
        ).where(
            or_(
                PropertyListing.village.ilike(f"%{query}%"),
                PropertyListing.mandal.ilike(f"%{query}%"),
                PropertyListing.district.ilike(f"%{query}%")
            )
        ).distinct().limit(10)
    )
    locations = result.all()
    
    suggestions = []
    for loc in locations:
        if loc.village and query.lower() in loc.village.lower():
            suggestions.append({
                "type": "village",
                "name": loc.village,
                "full": f"{loc.village}, {loc.mandal}, {loc.district}"
            })
        elif loc.mandal and query.lower() in loc.mandal.lower():
            suggestions.append({
                "type": "mandal",
                "name": loc.mandal,
                "full": f"{loc.mandal}, {loc.district}"
            })
        elif loc.district and query.lower() in loc.district.lower():
            suggestions.append({
                "type": "district",
                "name": loc.district,
                "full": loc.district
            })
    
    return suggestions

# ========== PRICE RANGE SUGGESTIONS ==========

@router.get("/price-suggestions")
async def get_price_suggestions(
    location: Optional[str] = Query(None),
    property_type: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)  # Changed to AsyncSession
):
    """
    Get price range suggestions for search
    """
    query = select(PropertyListing).where(
        PropertyListing.status == ListingStatus.APPROVED.value
    )
    
    if location:
        query = query.where(
            or_(
                PropertyListing.village.ilike(f"%{location}%"),
                PropertyListing.mandal.ilike(f"%{location}%"),
                PropertyListing.district.ilike(f"%{location}%")
            )
        )
    
    if property_type:
        query = query.where(PropertyListing.property_category == property_type)
    
    # Get price statistics
    result = await db.execute(query.limit(100))
    properties = result.scalars().all()
    prices = [p.expected_price for p in properties]
    
    if not prices:
        return {
            "suggested_ranges": [
                {"min": 0, "max": 5000000, "label": "Under ₹50L"},
                {"min": 5000000, "max": 10000000, "label": "₹50L - ₹1Cr"},
                {"min": 10000000, "max": 20000000, "label": "₹1Cr - ₹2Cr"},
                {"min": 20000000, "max": 50000000, "label": "₹2Cr - ₹5Cr"},
                {"min": 50000000, "max": None, "label": "Above ₹5Cr"}
            ]
        }
    
    min_price = min(prices)
    max_price = max(prices)
    avg_price = sum(prices) / len(prices)
    
    # Generate suggested ranges based on data
    ranges = []
    step = (max_price - min_price) / 4
    
    for i in range(4):
        range_min = min_price + (i * step)
        range_max = min_price + ((i + 1) * step)
        ranges.append({
            "min": round(range_min),
            "max": round(range_max),
            "label": f"₹{round(range_min/1000000,1)}M - ₹{round(range_max/1000000,1)}M"
        })
    
    ranges.append({
        "min": round(min_price + (4 * step)),
        "max": None,
        "label": f"Above ₹{round((min_price + (4 * step))/1000000,1)}M"
    })
    
    return {
        "statistics": {
            "min": min_price,
            "max": max_price,
            "avg": avg_price,
            "median": sorted(prices)[len(prices)//2] if prices else 0
        },
        "suggested_ranges": ranges
    }