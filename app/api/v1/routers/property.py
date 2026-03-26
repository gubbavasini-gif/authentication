from fastapi import APIRouter, Depends, HTTPException, status, Query, Body
from sqlalchemy.orm import Session
import uuid
import logging
from typing import List, Optional
from app.core.database import get_db
from app.models.users import User
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.listing import PropertyListing
from app.services.listing_service import ListingService  # Changed from PropertyService
from app.utils.security import get_current_user
from app.schemas.listing import (  
    SurveySearchRequest,
    ListingResponse as PropertySearchResponse,  # Alias if needed
    ListingDetailResponse as PropertyDetailResponse,
    SeedPropertyRequest,
    SearchResultResponse,
    ListingListResponse as PropertyListResponse,PublicPropertySearchResponse
)
 
router = APIRouter()
logger = logging.getLogger(__name__)
 
# ========== PUBLIC SEARCH ENDPOINTS ==========
 
 
 
@router.post("/search/survey", response_model=SearchResultResponse)
async def search_by_survey_number(
    search_request: SurveySearchRequest,
    db: AsyncSession = Depends(get_db)
):
 
    logger.info(f"Survey search: {search_request.survey_number}")
 
    listings, total_count = await ListingService.search_by_survey(
        db=db,
        survey_number=search_request.survey_number
    )
 
    property_responses = []
 
    for listing in listings:
        property_responses.append(
            PublicPropertySearchResponse(
                id=listing.id,
                survey_number=listing.survey_number,
                sub_survey_number=listing.sub_survey_number,
                village=listing.village,
                mandal=listing.mandal,
                district=listing.district,
                state=listing.state,
                pincode=listing.pincode,
                property_type=listing.property_category,
                total_area_sqft=listing.total_area_sqft,
                total_area_acres=listing.total_area_acres,
                expected_price=listing.expected_price
            )
        )
 
    return SearchResultResponse(
        success=True,
        message=f"Found {total_count} properties",
        total_count=total_count,
        properties=property_responses,
        search_criteria={"survey_number": search_request.survey_number}
    )
 
 
 
@router.get("/admin/all", response_model=PropertyListResponse)
async def get_all_properties(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
 
    if current_user.user_type != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
 
    result = await db.execute(
        select(PropertyListing).offset(skip).limit(limit)
    )
    properties = result.scalars().all()
 
    total = await db.scalar(
        select(func.count()).select_from(PropertyListing)
    )
 
    property_responses = []
 
    for prop in properties:
        property_responses.append(
            PropertySearchResponse(
                id=prop.id,
                seller_id=prop.seller_id,
                status=prop.status,
                verification_status=prop.verification_status,
                created_at=prop.created_at,
                updated_at=prop.updated_at,
                property_category=prop.property_category,
                property_subtype=prop.property_subtype,
                address=prop.address,
                village=prop.village,
                mandal=prop.mandal,
                district=prop.district,
                state=prop.state,
                pincode=prop.pincode,
                expected_price=prop.expected_price,
                survey_number=prop.survey_number,
                sub_survey_number=prop.sub_survey_number,
                total_area_sqft=prop.total_area_sqft,
                total_area_acres=prop.total_area_acres,
                owner_name=None,
                government_value=None,
                market_value=prop.expected_price,
                guidance_value=None
            )
        )
 
    return {
        "success": True,
        "total": total,
        "skip": skip,
        "limit": limit,
        "listings": property_responses
    }
 