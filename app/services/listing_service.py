from typing import List, Optional, Tuple
import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_

from app.models.listing import PropertyListing, ListingStatus, VerificationStatus
from app.schemas.listing import (
    PropertyTypeData,
    LocationData,
    BuildingDetails,
    LandDetails,
    PricingData,
    MediaData
)
from app.services.location_service import LocationService

logger = logging.getLogger(__name__)


class ListingService:
    """Service for property listing management"""

    # ------------------------------------------------
    # INTERNAL HELPER
    # ------------------------------------------------

    @staticmethod
    async def _get_listing(
        db: AsyncSession,
        listing_id: uuid.UUID
    ) -> Optional[PropertyListing]:

        result = await db.execute(
            select(PropertyListing).where(PropertyListing.id == listing_id)
        )
        return result.scalars().first()

    # ------------------------------------------------
    # CREATE
    # ------------------------------------------------

    @staticmethod
    async def create_draft_listing(
        db: AsyncSession,
        seller_id: uuid.UUID
    ) -> PropertyListing:

        listing = PropertyListing(
            seller_id=seller_id,
            status=ListingStatus.DRAFT.value,
            verification_status=VerificationStatus.PENDING.value
        )

        db.add(listing)
        await db.commit()
        await db.refresh(listing)

        return listing

    # ------------------------------------------------
    # PROPERTY TYPE
    # ------------------------------------------------

    @staticmethod
    async def update_property_type(
        db: AsyncSession,
        listing_id: uuid.UUID,
        data: PropertyTypeData
    ) -> PropertyListing:

        listing = await ListingService._get_listing(db, listing_id)

        if not listing:
            raise ValueError("Listing not found")

        listing.property_category = data.property_category
        listing.property_subtype = data.property_subtype

        await db.commit()
        await db.refresh(listing)

        return listing

    # ------------------------------------------------
    # LOCATION
    # ------------------------------------------------

    @staticmethod
    async def update_location(
        db: AsyncSession,
        listing_id: uuid.UUID,
        data: LocationData
    ) -> PropertyListing:

        listing = await ListingService._get_listing(db, listing_id)

        if not listing:
            raise ValueError("Listing not found")

        zone_type = data.zone_type

        if data.latitude and data.longitude and not zone_type:
            zone_type = LocationService.detect_zone_from_coordinates(
                data.latitude, data.longitude
            )

        listing.latitude = data.latitude
        listing.longitude = data.longitude
        listing.address = data.address
        listing.village = data.village
        listing.mandal = data.mandal
        listing.district = data.district
        listing.state = data.state
        listing.pincode = data.pincode
        listing.landmark = data.landmark
        listing.zone_type = zone_type

        await db.commit()
        await db.refresh(listing)

        return listing

    # ------------------------------------------------
    # LEGAL DOCUMENTS
    # ------------------------------------------------

    @staticmethod
    async def update_legal_document(
        db: AsyncSession,
        listing_id: uuid.UUID,
        doc_type: str,
        file_url: str
    ) -> PropertyListing:

        listing = await ListingService._get_listing(db, listing_id)

        if not listing:
            raise ValueError("Listing not found")

        docs = listing.legal_documents or {}

        if doc_type == "tax_receipt":
            receipts = docs.get("tax_receipts_urls", [])
            receipts.append(file_url)
            docs["tax_receipts_urls"] = receipts

        elif doc_type == "approval":
            approvals = docs.get("approval_urls", [])
            approvals.append(file_url)
            docs["approval_urls"] = approvals

        else:
            doc_map = {
                "sale_deed": "sale_deed_url",
                "encumbrance": "encumbrance_certificate_url",
                "pattadar": "pattadar_passbook_url"
            }

            if doc_type in doc_map:
                docs[doc_map[doc_type]] = file_url

        listing.legal_documents = docs

        await db.commit()
        await db.refresh(listing)

        return listing

    # ------------------------------------------------
    # BUILDING DETAILS
    # ------------------------------------------------

    @staticmethod
    async def update_building_details(
        db: AsyncSession,
        listing_id: uuid.UUID,
        data: BuildingDetails
    ) -> PropertyListing:

        listing = await ListingService._get_listing(db, listing_id)

        if not listing:
            raise ValueError("Listing not found")

        is_valid, message, _ = LocationService.validate_survey_number(
            data.survey_number, listing.district or ""
        )

        if not is_valid:
            raise ValueError(f"Survey number validation failed: {message}")

        listing.survey_number = data.survey_number
        listing.sub_survey_number = data.sub_survey_number
        listing.total_area_sqft = data.total_area_sqft
        listing.built_up_area = data.built_up_area
        listing.bedrooms = data.bedrooms
        listing.bathrooms = data.bathrooms
        listing.balconies = data.balconies
        listing.furnishing = data.furnishing
        listing.floors = data.floors
        listing.property_age = data.property_age
        listing.condition = data.condition
        listing.amenities = data.amenities

        await db.commit()
        await db.refresh(listing)

        return listing

    # ------------------------------------------------
    # LAND DETAILS
    # ------------------------------------------------

    @staticmethod
    async def update_land_details(
        db: AsyncSession,
        listing_id: uuid.UUID,
        data: LandDetails
    ) -> PropertyListing:

        listing = await ListingService._get_listing(db, listing_id)

        if not listing:
            raise ValueError("Listing not found")

        is_valid, message, _ = LocationService.validate_survey_number(
            data.survey_number, listing.district or ""
        )

        if not is_valid:
            raise ValueError(f"Survey number validation failed: {message}")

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

        await db.commit()
        await db.refresh(listing)

        return listing

    # ------------------------------------------------
    # PRICING
    # ------------------------------------------------

    @staticmethod
    async def update_pricing(
        db: AsyncSession,
        listing_id: uuid.UUID,
        data: PricingData
    ) -> PropertyListing:

        listing = await ListingService._get_listing(db, listing_id)

        if not listing:
            raise ValueError("Listing not found")

        listing.expected_price = data.expected_price
        listing.is_negotiable = data.is_negotiable
        listing.payment_terms = data.payment_terms
        listing.possession_status = data.possession_status
        listing.possession_date = data.possession_date

        if listing.total_area_sqft and listing.total_area_sqft > 0:
            listing.price_per_sqft = data.expected_price / listing.total_area_sqft

        if listing.total_area_acres and listing.total_area_acres > 0:
            listing.price_per_acre = data.expected_price / listing.total_area_acres

        await db.commit()
        await db.refresh(listing)

        return listing

    # ------------------------------------------------
    # MEDIA
    # ------------------------------------------------

    @staticmethod
    async def add_media(
        db: AsyncSession,
        listing_id: uuid.UUID,
        media_type: str,
        file_url: str
    ) -> PropertyListing:

        listing = await ListingService._get_listing(db, listing_id)

        if not listing:
            raise ValueError("Listing not found")

        media_map = {
            "photo": "photos",
            "video": "videos",
            "floor_plan": "floor_plans",
            "drone": "drone_footage"
        }

        if media_type in media_map:
            field_name = media_map[media_type]
            current = getattr(listing, field_name) or []
            current.append(file_url)
            setattr(listing, field_name, current)

        await db.commit()
        await db.refresh(listing)

        return listing

    # ------------------------------------------------
    # SUBMIT FOR VERIFICATION
    # ------------------------------------------------

    @staticmethod
    async def submit_for_verification(
        db: AsyncSession,
        listing_id: uuid.UUID
    ) -> PropertyListing:

        listing = await ListingService._get_listing(db, listing_id)

        if not listing:
            raise ValueError("Listing not found")

        if not listing.property_category:
            raise ValueError("Property type is required")

        if not listing.address or not listing.village:
            raise ValueError("Location details are required")

        if not listing.survey_number:
            raise ValueError("Survey number is required")

        if not listing.expected_price:
            raise ValueError("Price is required")

        listing.status = ListingStatus.UNDER_REVIEW.value
        listing.verification_status = VerificationStatus.PENDING.value

        await db.commit()
        await db.refresh(listing)

        return listing

    # ------------------------------------------------
    # USER LISTINGS
    # ------------------------------------------------

    @staticmethod
    async def get_user_listings(
        db: AsyncSession,
        user_id: uuid.UUID,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 50
    ) -> Tuple[List[PropertyListing], int]:

        query = select(PropertyListing).where(
            PropertyListing.seller_id == user_id
        )

        if status:
            query = query.where(PropertyListing.status == status)

        count_query = select(func.count()).select_from(query.subquery())
        total = await db.scalar(count_query)

        result = await db.execute(
            query.order_by(PropertyListing.created_at.desc())
            .offset(skip)
            .limit(limit)
        )

        listings = result.scalars().all()

        return listings, total

    # ------------------------------------------------
    # GET LISTING
    # ------------------------------------------------

    @staticmethod
    async def get_listing(
        db: AsyncSession,
        listing_id: uuid.UUID,
        user_id: Optional[uuid.UUID] = None
    ) -> Optional[PropertyListing]:

        query = select(PropertyListing).where(
            PropertyListing.id == listing_id
        )

        if user_id:
            query = query.where(PropertyListing.seller_id == user_id)

        result = await db.execute(query)

        return result.scalars().first()

    # ------------------------------------------------
    # DELETE DRAFT
    # ------------------------------------------------

    @staticmethod
    async def delete_draft(
        db: AsyncSession,
        listing_id: uuid.UUID,
        user_id: uuid.UUID
    ) -> bool:

        result = await db.execute(
            select(PropertyListing).where(
                PropertyListing.id == listing_id,
                PropertyListing.seller_id == user_id,
                PropertyListing.status == ListingStatus.DRAFT.value
            )
        )

        listing = result.scalars().first()

        if not listing:
            return False

        await db.delete(listing)
        await db.commit()

        return True

    # ------------------------------------------------
    # SEARCH BY SURVEY
    # ------------------------------------------------

    @staticmethod
    async def search_by_survey(
        db: AsyncSession,
        survey_number: str,
        skip: int = 0,
        limit: int = 50
    ) -> Tuple[List[PropertyListing], int]:

        query = select(PropertyListing).where(
            PropertyListing.status == ListingStatus.APPROVED.value,
            PropertyListing.survey_number.ilike(f"%{survey_number}%")
        )

        count_query = select(func.count()).select_from(query.subquery())
        total_count = await db.scalar(count_query)

        result = await db.execute(
            query.offset(skip).limit(limit)
        )

        listings = result.scalars().all()

        return listings, total_count

    # ------------------------------------------------
    # APPROVED LISTING BY ID
    # ------------------------------------------------

    @staticmethod
    async def get_approved_listing_by_id(
        db: AsyncSession,
        listing_id: uuid.UUID
    ) -> Optional[PropertyListing]:

        result = await db.execute(
            select(PropertyListing).where(
                PropertyListing.id == listing_id,
                PropertyListing.status == ListingStatus.APPROVED.value
            )
        )

        return result.scalars().first()

    # ------------------------------------------------
    # GET ALL APPROVED LISTINGS
    # ------------------------------------------------

    @staticmethod
    async def get_all_approved_listings(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 50
    ) -> Tuple[List[PropertyListing], int]:

        query = select(PropertyListing).where(
            PropertyListing.status == ListingStatus.APPROVED.value
        )

        count_query = select(func.count()).select_from(query.subquery())
        total = await db.scalar(count_query)

        result = await db.execute(
            query.order_by(PropertyListing.created_at.desc())
            .offset(skip)
            .limit(limit)
        )

        listings = result.scalars().all()

        return listings, total

    # ------------------------------------------------
    # ADVANCED SEARCH
    # ------------------------------------------------

    @staticmethod
    async def search_listings_by_criteria(
        db: AsyncSession,
        village: Optional[str] = None,
        district: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        min_area: Optional[float] = None,
        property_category: Optional[str] = None,
        skip: int = 0,
        limit: int = 50
    ) -> Tuple[List[PropertyListing], int]:

        query = select(PropertyListing).where(
            PropertyListing.status == ListingStatus.APPROVED.value
        )

        if village:
            query = query.where(PropertyListing.village.ilike(f"%{village}%"))

        if district:
            query = query.where(PropertyListing.district.ilike(f"%{district}%"))

        if min_price:
            query = query.where(PropertyListing.expected_price >= min_price)

        if max_price:
            query = query.where(PropertyListing.expected_price <= max_price)

        if min_area:
            query = query.where(
                or_(
                    PropertyListing.total_area_acres >= min_area,
                    PropertyListing.total_area_sqft >= (min_area * 43560)
                )
            )

        if property_category:
            query = query.where(
                PropertyListing.property_category == property_category
            )

        count_query = select(func.count()).select_from(query.subquery())
        total = await db.scalar(count_query)

        result = await db.execute(
            query.order_by(PropertyListing.created_at.desc())
            .offset(skip)
            .limit(limit)
        )

        listings = result.scalars().all()

        return listings, total