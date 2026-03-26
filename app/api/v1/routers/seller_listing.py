from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Query
from sqlalchemy.orm import Session
from datetime import datetime
import uuid
import logging
from pathlib import Path
from typing import List, Optional
from app.core.database import get_db
from app.models.users import User, UserType
from app.models.listing import PropertyListing, ListingStatus, VerificationStatus
from app.services.location_service import LocationService
from app.services.email_service import EmailService
from app.utils.security import get_current_user
from app.schemas.listing import (
    PropertyTypeData, LocationData, LandDetails,
    PricingData, ListingResponse, ListingDetailResponse
)

router = APIRouter()
logger = logging.getLogger(__name__)
email_service = EmailService()

# ========== HELPER FUNCTIONS ==========

def check_seller_access(user: User):
    """Check if user is seller, agent, or builder"""
    allowed_types = [UserType.SELLER.value, UserType.AGENT.value, UserType.BUILDER.value]
    if user.user_type not in allowed_types:
        raise HTTPException(403, "Only sellers, agents, and builders can list properties")
    return True

async def save_upload_file(
    user_id: str,
    listing_id: str,
    document_type: str,
    file: UploadFile
) -> Optional[str]:
    """Save uploaded file and return URL"""
    if not file or not file.filename:
        return None
    
    ALLOWED_DOCS = ["application/pdf", "image/jpeg", "image/png", "image/jpg"]
    
    if file.content_type not in ALLOWED_DOCS:
        raise HTTPException(400, "Invalid document format. Allowed: PDF, JPEG, PNG")
    
    max_size = 10 * 1024 * 1024  # 10MB
    contents = await file.read()
    if len(contents) > max_size:
        raise HTTPException(400, f"File size exceeds 10MB")
    
    # Generate filename
    ext = file.filename.split('.')[-1].lower() or 'jpg'
    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
    unique_id = uuid.uuid4().hex[:8]
    filename = f"{document_type}_{timestamp}_{unique_id}.{ext}"
    
    # Create directory
    upload_dir = Path.cwd() / "uploads" / "listings" / str(user_id) / str(listing_id) / "documents" / document_type
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    # Save file
    file_path = upload_dir / filename
    with open(file_path, "wb") as f:
        f.write(contents)
    
    logger.info(f"File saved: {file_path}")
    return f"/uploads/listings/{user_id}/{listing_id}/documents/{document_type}/{filename}"

async def get_user_listing(listing_id: uuid.UUID, user_id: uuid.UUID, db: Session) -> PropertyListing:
    """Get listing and verify ownership"""
    listing = db.query(PropertyListing).filter(
        PropertyListing.id == listing_id,
        PropertyListing.seller_id == user_id
    ).first()
    if not listing:
        raise HTTPException(404, "Listing not found")
    return listing


# ========== CREATE LISTING ==========

@router.post("/land/listings", status_code=201)
async def create_land_listing(
    property_type: PropertyTypeData,
    location: LocationData,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new land listing (draft)"""
    check_seller_access(current_user)
    
    listing = PropertyListing(
        id=uuid.uuid4(),
        seller_id=current_user.id,
        property_category=property_type.property_category,
        property_subtype=property_type.property_subtype,
        address=location.address,
        village=location.village,
        mandal=location.mandal,
        district=location.district,
        state=location.state,
        pincode=location.pincode,
        landmark=location.landmark,
        zone_type=location.zone_type,
        status=ListingStatus.DRAFT.value,
        verification_status=VerificationStatus.PENDING.value
    )
    
    db.add(listing)
    db.commit()
    db.refresh(listing)
    
    return {
        "success": True,
        "listing_id": listing.id,
        "status": listing.status,
        "message": "Listing created. Please complete all details and submit for verification."
    }


# ========== LOCATION COORDINATES ==========

@router.post("/land/listings/{listing_id}/coordinates")
async def update_listing_coordinates(
    listing_id: uuid.UUID,
    latitude: float = Form(..., description="Latitude from map pin", ge=-90, le=90),
    longitude: float = Form(..., description="Longitude from map pin", ge=-180, le=180),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update latitude and longitude after seller pins location on map"""
    listing = await get_user_listing(listing_id, current_user.id, db)
    
    listing.latitude = latitude
    listing.longitude = longitude
    
    # Auto-detect zone based on coordinates
    zone = LocationService.detect_zone_from_coordinates(latitude, longitude)
    if zone:
        listing.zone_type = zone
    
    db.commit()
    
    return {
        "success": True,
        "message": "Location coordinates updated",
        "latitude": latitude,
        "longitude": longitude,
        "zone_detected": zone
    }


@router.get("/land/listings/{listing_id}/coordinates")
async def get_listing_coordinates(
    listing_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get current coordinates for a listing"""
    listing = await get_user_listing(listing_id, current_user.id, db)
    
    return {
        "listing_id": listing_id,
        "has_coordinates": listing.latitude is not None and listing.longitude is not None,
        "latitude": listing.latitude,
        "longitude": listing.longitude,
        "zone_type": listing.zone_type
    }


# ========== GET LISTINGS ==========

@router.get("/land/my-listings", response_model=List[ListingResponse])
async def get_my_land_listings(
    status: Optional[str] = Query(None, description="Filter by status: draft/under_review/approved/rejected/sold"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all land listings for the current user"""
    check_seller_access(current_user)
    
    query = db.query(PropertyListing).filter(
        PropertyListing.seller_id == current_user.id,
        PropertyListing.property_category.in_(["land", "agricultural"])
    )
    
    if status:
        query = query.filter(PropertyListing.status == status)
    
    listings = query.order_by(PropertyListing.created_at.desc()).offset(skip).limit(limit).all()
    return listings


'''@router.get("/land/listings/{listing_id}", response_model=ListingDetailResponse)
async def get_land_listing(
    listing_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific land listing by ID"""
    return await get_user_listing(listing_id, current_user.id, db)'''


# ========== UPDATE LISTING DETAILS ==========

@router.put("/land/listings/{listing_id}/details")
async def update_land_details(
    listing_id: uuid.UUID,
    data: LandDetails,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update land details"""
    listing = await get_user_listing(listing_id, current_user.id, db)
    
    # Validate property type
    if listing.property_category not in ["land", "agricultural"]:
        raise HTTPException(400, "This endpoint is only for land/agricultural properties")
    
    # Validate survey number
    valid, message, _ = LocationService.validate_survey_number(data.survey_number, listing.district)
    if not valid:
        raise HTTPException(400, f"Survey validation failed: {message}")
    
    # Update fields
    listing.survey_number = data.survey_number
    listing.sub_survey_number = data.sub_survey_number
    listing.total_area_acres = data.total_area_acres
    listing.total_area_sqft = data.total_area_sqft
    listing.land_use = data.land_use
    listing.soil_type = data.soil_type
    listing.water_availability = data.water_availability
    listing.road_access = data.road_access
    listing.road_width = data.road_width
    listing.is_corner_plot = data.is_corner_plot
    listing.amenities = data.amenities
    db.commit()
    
    return {"success": True, "message": "Land details updated"}


@router.put("/land/listings/{listing_id}/pricing")
async def update_land_pricing(
    listing_id: uuid.UUID,
    data: PricingData,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update pricing for land listing"""
    listing = await get_user_listing(listing_id, current_user.id, db)
    
    listing.expected_price = data.expected_price
    listing.is_negotiable = data.is_negotiable
    listing.payment_terms = data.payment_terms
    listing.possession_status = data.possession_status
    listing.possession_date = data.possession_date
    
    # Calculate per-acre price
    if listing.total_area_acres:
        listing.price_per_acre = data.expected_price / listing.total_area_acres
    
    db.commit()
    
    return {"success": True, "message": "Pricing updated"}


# ========== DOCUMENT UPLOADS ==========

async def handle_document_upload(
    listing_id: uuid.UUID,
    file: UploadFile,
    doc_type: str,
    current_user: User,
    db: Session,
    is_multi: bool = False
):
    """Handle document upload for land listings"""
    from app.models.listing import ListingDocument
    
    logger.info(f"Uploading {doc_type} for listing {listing_id}")
    
    listing = await get_user_listing(listing_id, current_user.id, db)
    
    file_url = await save_upload_file(str(current_user.id), str(listing_id), doc_type, file)
    if not file_url:
        raise HTTPException(500, "Failed to upload file")
    
    # Store in listing_documents table
    listing_doc = ListingDocument(
        listing_id=listing_id,
        document_type=doc_type,
        document_url=file_url,
        file_name=file.filename,
        file_size_bytes=file.size if hasattr(file, 'size') else None,
        mime_type=file.content_type
    )
    db.add(listing_doc)
    
    # Also update JSON field for backward compatibility
    docs = listing.legal_documents or {}
    
    if is_multi:
        collection_key = f"{doc_type}_urls"
        collection = docs.get(collection_key, [])
        collection.append(file_url)
        docs[collection_key] = collection
    else:
        doc_key = f"{doc_type}_url"
        docs[doc_key] = file_url
    
    listing.legal_documents = docs
    db.commit()
    
    doc_names = {
        "sale_deed": "Sale Deed",
        "encumbrance": "Encumbrance Certificate",
        "tax_receipt": "Tax Receipt",
        "pattadar": "Pattadar Passbook",
        "conversion": "Land Use Conversion Certificate"
    }
    
    return {
        "success": True,
        "message": f"{doc_names.get(doc_type, doc_type)} uploaded successfully",
        "file_url": file_url
    }


@router.post("/land/listings/{listing_id}/documents/sale-deed")
async def upload_sale_deed(
    listing_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload Sale Deed"""
    return await handle_document_upload(listing_id, file, "sale_deed", current_user, db)


@router.post("/land/listings/{listing_id}/documents/encumbrance")
async def upload_encumbrance(
    listing_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload Encumbrance Certificate"""
    return await handle_document_upload(listing_id, file, "encumbrance", current_user, db)


@router.post("/land/listings/{listing_id}/documents/tax-receipt")
async def upload_tax_receipt(
    listing_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload Tax Receipt (can upload multiple)"""
    return await handle_document_upload(listing_id, file, "tax_receipt", current_user, db, is_multi=True)


@router.post("/land/listings/{listing_id}/documents/pattadar")
async def upload_pattadar(
    listing_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload Pattadar Passbook (for agricultural land only)"""
    listing = await get_user_listing(listing_id, current_user.id, db)
    
    if listing.property_category != "agricultural":
        raise HTTPException(400, "Pattadar passbook is only for agricultural land")
    
    return await handle_document_upload(listing_id, file, "pattadar", current_user, db)


@router.post("/land/listings/{listing_id}/documents/conversion")
async def upload_conversion(
    listing_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload Land Use Conversion Certificate (optional)"""
    return await handle_document_upload(listing_id, file, "conversion", current_user, db)

@router.post("/land/listings/{listing_id}/documents/building-approval")
async def upload_building_approval(
    listing_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Upload Building Approval Document
    (Municipal approval / layout approval certificate)
    """
    return await handle_document_upload(
        listing_id=listing_id,
        file=file,
        doc_type="building_approval",
        current_user=current_user,
        db=db
    )


# ========== DOCUMENT STATUS ==========

@router.get("/land/listings/{listing_id}/documents")
async def get_document_status(
    listing_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get status of all uploaded documents"""
    from app.models.listing import ListingDocument
    
    listing = await get_user_listing(listing_id, current_user.id, db)
    
    # Check both the database table and JSON field for backward compatibility
    docs = listing.legal_documents or {}
    
    # Also check listing_documents table
    db_docs = db.query(ListingDocument).filter(
        ListingDocument.listing_id == listing_id
    ).all()
    
    # Create a set of document types that exist in the database
    db_doc_types = {doc.document_type for doc in db_docs}
    
    status = {
        "sale_deed": {
            "uploaded": "sale_deed_url" in docs or "sale_deed" in db_doc_types,
            "url": docs.get("sale_deed_url")
        },
        "encumbrance": {
            "uploaded": "encumbrance_url" in docs or "encumbrance" in db_doc_types,
            "url": docs.get("encumbrance_url")
        },
        "tax_receipts": {
            "uploaded": "tax_receipt_urls" in docs or "tax_receipt" in db_doc_types,
            "count": len(docs.get("tax_receipt_urls", [])) + len([d for d in db_docs if d.document_type == "tax_receipt"]),
            "urls": docs.get("tax_receipt_urls", [])
        }
    }
    
    if listing.property_category == "agricultural":
        status["pattadar"] = {
            "uploaded": "pattadar_url" in docs or "pattadar" in db_doc_types,
            "url": docs.get("pattadar_url")
        }
    
    if "conversion_url" in docs or "conversion" in db_doc_types:
        status["conversion"] = {
            "uploaded": True,
            "url": docs.get("conversion_url")
        }
    
    return status


# ========== DOCUMENT REQUIREMENTS ==========

@router.get("/land/documents/requirements")
async def get_document_requirements(
    land_type: str = Query(..., description="land/agricultural"),
    current_user: User = Depends(get_current_user)
):
    """Get document requirements based on land type"""
    check_seller_access(current_user)
    
    required = [
        {"id": "sale_deed", "name": "Sale Deed", "required": True},
        {"id": "encumbrance", "name": "Encumbrance Certificate", "required": True},
        {"id": "tax_receipt", "name": "Tax Receipts", "required": True, "multiple": True}
    ]
    
    additional = []
    
    if land_type == "agricultural":
        additional.append({"id": "pattadar", "name": "Pattadar Passbook", "required": True})
    
    additional.append({"id": "conversion", "name": "Land Use Conversion Certificate", "required": False})
    
    return {
        "land_type": land_type,
        "required_documents": required,
        "additional_documents": additional
    }

# ========== MEDIA MANAGEMENT ==========

@router.post("/land/listings/{listing_id}/media/photos")
async def upload_listing_photo(
    listing_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload property photo (multiple allowed)"""

    listing = await get_user_listing(listing_id, current_user.id, db)

    file_url = await save_upload_file(
        str(current_user.id),
        str(listing_id),
        "photos",
        file
    )

    photos = listing.photos or []
    photos.append(file_url)

    listing.photos = photos
    db.commit()

    return {
        "success": True,
        "message": "Photo uploaded successfully",
        "photos": photos
    }


@router.post("/land/listings/{listing_id}/media/videos")
async def upload_listing_video(
    listing_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload property video"""

    listing = await get_user_listing(listing_id, current_user.id, db)

    file_url = await save_upload_file(
        str(current_user.id),
        str(listing_id),
        "videos",
        file
    )

    videos = listing.videos or []
    videos.append(file_url)

    listing.videos = videos
    db.commit()

    return {
        "success": True,
        "message": "Video uploaded successfully",
        "videos": videos
    }


@router.post("/land/listings/{listing_id}/media/floor-plans")
async def upload_floor_plan(
    listing_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload property floor plan"""

    listing = await get_user_listing(listing_id, current_user.id, db)

    file_url = await save_upload_file(
        str(current_user.id),
        str(listing_id),
        "floor_plans",
        file
    )

    floor_plans = listing.floor_plans or []
    floor_plans.append(file_url)

    listing.floor_plans = floor_plans
    db.commit()

    return {
        "success": True,
        "message": "Floor plan uploaded successfully",
        "floor_plans": floor_plans
    }


@router.post("/land/listings/{listing_id}/media/360-tour")
async def upload_360_tour(
    listing_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload 360° tour or drone footage"""

    listing = await get_user_listing(listing_id, current_user.id, db)

    file_url = await save_upload_file(
        str(current_user.id),
        str(listing_id),
        "drone_footage",
        file
    )

    tours = listing.drone_footage or []
    tours.append(file_url)

    listing.drone_footage = tours
    db.commit()

    return {
        "success": True,
        "message": "360° tour uploaded successfully",
        "tours": tours
    }





# ========== DELETE LISTING ==========

@router.delete("/land/listings/{listing_id}")
async def delete_listing(
    listing_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a draft listing"""
    listing = await get_user_listing(listing_id, current_user.id, db)
    
    if listing.status != ListingStatus.DRAFT.value:
        raise HTTPException(400, "Only draft listings can be deleted")
    
    db.delete(listing)
    db.commit()
    
    return {"success": True, "message": "Listing deleted"}


# ========== SUBMIT FOR VERIFICATION ==========

@router.post("/land/listings/{listing_id}/submit")
async def submit_listing(
    listing_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Submit land listing for verification"""
    listing = await get_user_listing(listing_id, current_user.id, db)
    
    # Basic validation
    if not listing.survey_number:
        raise HTTPException(400, "Survey number is required")
    if not listing.total_area_acres:
        raise HTTPException(400, "Land area is required")
    if not listing.expected_price:
        raise HTTPException(400, "Price is required")
    
    listing.status = ListingStatus.UNDER_REVIEW.value
    listing.verification_status = VerificationStatus.PENDING.value
    db.commit()
    
    return {"success": True, "message": "Listing submitted for verification"}