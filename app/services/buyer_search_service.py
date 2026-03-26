from typing import List, Optional, Tuple, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func, desc, asc
from datetime import datetime, timedelta
import uuid
import logging
import random
import math
from math import radians, sin, cos, sqrt, atan2

from app.models.listing import PropertyListing, ListingStatus
from app.models.users import User
from app.schemas.buyer_search import (
    BuyerSearchRequest, PropertyCard, MapMarker, PriceHeatmapPoint,
    SortBy, PropertyType
)

logger = logging.getLogger(__name__)

class BuyerSearchService:
    """Service for buyer property search"""
    
    @staticmethod
    def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two coordinates in km"""
        R = 6371  # Earth's radius in km
        
        dlat = radians(lat2 - lat1)
        dlon = radians(lon2 - lon1)
        
        a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        
        return R * c
    
    @staticmethod
    async def search_properties(
        db: AsyncSession,
        search_request: BuyerSearchRequest
    ) -> Tuple[List[PropertyListing], int, Dict[str, Any]]:
        """
        Search properties based on criteria
        Returns: (properties, total_count, aggregations)
        """
        
        # Base query - only approved listings
        stmt = select(PropertyListing).where(
            PropertyListing.status == ListingStatus.APPROVED.value
        )
        
        # Location filtering
        if search_request.latitude and search_request.longitude:
            # Geospatial filtering - get all and filter in Python
            # In production, use PostGIS or Elasticsearch
            result = await db.execute(stmt)
            all_properties = result.scalars().all()
            filtered_properties = []
            
            for prop in all_properties:
                if prop.latitude and prop.longitude:
                    distance = BuyerSearchService.haversine_distance(
                        search_request.latitude,
                        search_request.longitude,
                        prop.latitude,
                        prop.longitude
                    )
                    if distance <= search_request.radius_km:
                        prop.distance_km = distance
                        filtered_properties.append(prop)
            
            # Sort by distance
            filtered_properties.sort(key=lambda x: x.distance_km)
            
            # Apply other filters
            properties = []
            for prop in filtered_properties:
                if BuyerSearchService.apply_filters(prop, search_request):
                    properties.append(prop)
            
            total_count = len(properties)
            
            # Apply pagination
            start = (search_request.page - 1) * search_request.page_size
            end = start + search_request.page_size
            paginated_properties = properties[start:end]
            
            # Calculate aggregations
            aggregations = BuyerSearchService.calculate_aggregations(properties)
            
            return paginated_properties, total_count, aggregations
            
        else:
            # Text-based location search
            if search_request.location and search_request.location.lower() != "all":
                location_term = f"%{search_request.location}%"
                stmt = stmt.where(
                    or_(
                        PropertyListing.address.ilike(location_term),
                        PropertyListing.village.ilike(location_term),
                        PropertyListing.mandal.ilike(location_term),
                        PropertyListing.district.ilike(location_term),
                        PropertyListing.landmark.ilike(location_term)
                    )
                )
            
            # Apply all filters
            if search_request.min_price:
                stmt = stmt.where(PropertyListing.expected_price >= search_request.min_price)
            
            if search_request.max_price:
                stmt = stmt.where(PropertyListing.expected_price <= search_request.max_price)
            
            if search_request.property_type != PropertyType.ALL:
                stmt = stmt.where(PropertyListing.property_category == search_request.property_type.value)
            
            if search_request.bedrooms:
                stmt = stmt.where(PropertyListing.bedrooms >= search_request.bedrooms)
            
            if search_request.min_area_sqft:
                stmt = stmt.where(
                    or_(
                        PropertyListing.total_area_sqft >= search_request.min_area_sqft,
                        PropertyListing.total_area_sqft.is_(None)
                    )
                )
            
            if search_request.max_area_sqft:
                stmt = stmt.where(
                    or_(
                        PropertyListing.total_area_sqft <= search_request.max_area_sqft,
                        PropertyListing.total_area_sqft.is_(None)
                    )
                )
            
            # Verification filters
            if search_request.verified_owners_only:
                # Join with users table to check verification
                stmt = stmt.join(User, PropertyListing.seller_id == User.id).where(
                    User.is_email_verified == True,
                    User.is_phone_verified == True
                )
            
            if search_request.clear_title_only:
                # Mock - in production, check legal_documents
                pass
            
            if search_request.rera_approved_only:
                # Mock - in production, check rera fields
                pass
            
            if search_request.bank_loan_ready_only:
                # Mock - in production, check bank approval
                pass
            
            # Get total count before sorting/pagination
            count_stmt = select(func.count()).select_from(PropertyListing).where(
                PropertyListing.status == ListingStatus.APPROVED.value
            )
            if search_request.location and search_request.location.lower() != "all":
                count_stmt = count_stmt.where(
                    or_(
                        PropertyListing.address.ilike(f"%{search_request.location}%"),
                        PropertyListing.village.ilike(f"%{search_request.location}%"),
                        PropertyListing.mandal.ilike(f"%{search_request.location}%"),
                        PropertyListing.district.ilike(f"%{search_request.location}%"),
                        PropertyListing.landmark.ilike(f"%{search_request.location}%")
                    )
                )
            if search_request.min_price:
                count_stmt = count_stmt.where(PropertyListing.expected_price >= search_request.min_price)
            if search_request.max_price:
                count_stmt = count_stmt.where(PropertyListing.expected_price <= search_request.max_price)
            if search_request.property_type != PropertyType.ALL:
                count_stmt = count_stmt.where(PropertyListing.property_category == search_request.property_type.value)
            
            count_result = await db.execute(count_stmt)
            total_count = count_result.scalar()
            
            # Apply sorting
            if search_request.sort_by == SortBy.PRICE_LOW_TO_HIGH:
                stmt = stmt.order_by(PropertyListing.expected_price.asc())
            elif search_request.sort_by == SortBy.PRICE_HIGH_TO_LOW:
                stmt = stmt.order_by(PropertyListing.expected_price.desc())
            elif search_request.sort_by == SortBy.NEWEST:
                stmt = stmt.order_by(PropertyListing.created_at.desc())
            elif search_request.sort_by == SortBy.AREA_LOW_TO_HIGH:
                stmt = stmt.order_by(PropertyListing.total_area_sqft.asc().nulls_last())
            elif search_request.sort_by == SortBy.AREA_HIGH_TO_LOW:
                stmt = stmt.order_by(PropertyListing.total_area_sqft.desc().nulls_last())
            else:  # RELEVANCE - use created_at as proxy
                stmt = stmt.order_by(PropertyListing.created_at.desc())
            
            # Apply pagination
            stmt = stmt.offset(
                (search_request.page - 1) * search_request.page_size
            ).limit(search_request.page_size)
            
            result = await db.execute(stmt)
            properties = result.scalars().all()
            
            # Calculate aggregations - need to sample for aggregations
            sample_stmt = select(PropertyListing).where(
                PropertyListing.status == ListingStatus.APPROVED.value
            ).limit(1000)
            sample_result = await db.execute(sample_stmt)
            all_matching = sample_result.scalars().all()
            aggregations = BuyerSearchService.calculate_aggregations(all_matching)
            
            return properties, total_count, aggregations
    
    @staticmethod
    def apply_filters(property: PropertyListing, search_request: BuyerSearchRequest) -> bool:
        """Apply all filters to a property"""
        
        # Price filter
        if search_request.min_price and property.expected_price < search_request.min_price:
            return False
        if search_request.max_price and property.expected_price > search_request.max_price:
            return False
        
        # Property type filter
        if (search_request.property_type != PropertyType.ALL and 
            property.property_category != search_request.property_type.value):
            return False
        
        # Bedrooms filter
        if search_request.bedrooms and (not property.bedrooms or property.bedrooms < search_request.bedrooms):
            return False
        
        # Area filter
        if search_request.min_area_sqft:
            if property.total_area_sqft and property.total_area_sqft < search_request.min_area_sqft:
                return False
        if search_request.max_area_sqft:
            if property.total_area_sqft and property.total_area_sqft > search_request.max_area_sqft:
                return False
        
        # Verification filters would need user data
        # For now, just pass
        
        return True
    
    @staticmethod
    def calculate_aggregations(properties: List[PropertyListing]) -> Dict[str, Any]:
        """Calculate aggregations for search results"""
        
        if not properties:
            return {
                "price_range": {"min": 0, "max": 0, "avg": 0},
                "property_type_counts": {},
                "verification_counts": {"verified": 0, "total": 0}
            }
        
        prices = [p.expected_price for p in properties if p.expected_price]
        property_types = {}
        verified_count = 0
        
        for prop in properties:
            # Property type counts
            ptype = prop.property_category or "other"
            property_types[ptype] = property_types.get(ptype, 0) + 1
            
            # Mock verification score
            if random.random() > 0.3:
                verified_count += 1
        
        return {
            "price_range": {
                "min": min(prices) if prices else 0,
                "max": max(prices) if prices else 0,
                "avg": sum(prices) / len(prices) if prices else 0
            },
            "property_type_counts": property_types,
            "verification_counts": {
                "verified": verified_count,
                "total": len(properties)
            }
        }
    
    @staticmethod
    async def create_property_card(property: PropertyListing, db: AsyncSession) -> PropertyCard:
        """Convert PropertyListing to PropertyCard"""

        # -------- Verification Score --------
        verification_score = 60

        seller_result = await db.execute(
            select(User).where(User.id == property.seller_id)
        )
        seller = seller_result.scalar_one_or_none()

        if seller:
            if seller.is_email_verified and seller.is_phone_verified:
                verification_score += 20

        if property.legal_documents:
            doc_count = len(property.legal_documents)
            verification_score += min(doc_count * 5, 20)

        verification_score = min(verification_score, 100)

        # -------- Badges --------
        is_verified_owner = verification_score > 70
        is_clear_title = verification_score > 75
        is_rera_approved = property.property_category in ["residential", "commercial"] and verification_score > 65
        is_bank_loan_ready = verification_score > 80

        # -------- Image --------
        primary_image = property.photos[0] if property.photos else None

        # -------- Title --------
        title_parts = []
        if property.property_category:
            title_parts.append(property.property_category.title())
        if property.bedrooms:
            title_parts.append(f"{property.bedrooms} BHK")
        if property.village:
            title_parts.append(f"in {property.village}")

        title = " ".join(title_parts) if title_parts else "Property"

        # -------- Area Fix --------
        area_sqft = (
            property.total_area_acres * 43560
            if property.total_area_acres else None
        )

        # -------- FINAL SAFE RETURN --------
        return PropertyCard(
            id=property.id,
            title=title,

            property_type=property.property_category or "property",

            location=f"{property.village or ''}, {property.district or ''}",

            # ✅ FIX: never allow None for required fields
            address=property.address or "",
            village=property.village or "",
            district=property.district or "",

            price=property.expected_price or 0,

            price_per_sqft=property.price_per_sqft,

            area_sqft=area_sqft,
            area_acres=property.total_area_acres,
            bedrooms=property.bedrooms or 0,
            bathrooms=property.bathrooms or 0,

            is_verified_owner=is_verified_owner,
            is_clear_title=is_clear_title,
            is_rera_approved=is_rera_approved,
            is_bank_loan_ready=is_bank_loan_ready,

            verification_score=verification_score,

            primary_image=primary_image,
            image_count=len(property.photos) if property.photos else 0,

            latitude=property.latitude,
            longitude=property.longitude,
            distance_km=getattr(property, 'distance_km', None),
            listed_at=property.created_at or datetime.utcnow()
        )
        
    @staticmethod
    def generate_map_markers(properties: List[PropertyListing]) -> List[MapMarker]:
        """Generate map markers from properties"""
        markers = []
        
        for prop in properties:
            if prop.latitude and prop.longitude:
                markers.append(MapMarker(
                    id=prop.id,
                    latitude=prop.latitude,
                    longitude=prop.longitude,
                    price=prop.expected_price,
                    property_type=prop.property_category or "other",
                    verification_score=random.randint(60, 100),  # Mock
                    cluster_id=None  # Frontend can cluster
                ))
        
        return markers
    
    @staticmethod
    def generate_heatmap_data(properties: List[PropertyListing]) -> List[PriceHeatmapPoint]:
        """Generate heatmap data for price visualization"""
        points = []
        
        for prop in properties:
            if prop.latitude and prop.longitude and prop.price_per_sqft:
                # Normalize intensity (0-1) based on price_per_sqft
                intensity = min(prop.price_per_sqft / 10000, 1.0) if prop.price_per_sqft else 0.5
                
                points.append(PriceHeatmapPoint(
                    latitude=prop.latitude,
                    longitude=prop.longitude,
                    price_per_sqft=prop.price_per_sqft,
                    intensity=intensity
                ))
        
        return points
    
    @staticmethod
    async def save_search(
        db: AsyncSession,
        user_id: uuid.UUID,
        name: str,
        criteria: Dict[str, Any],
        enable_alert: bool = True
    ) -> Dict[str, Any]:
        """Save a search for future use"""
        
        # In production, save to database
        search_id = uuid.uuid4()
        
        # Example of saving to database if you have a SavedSearch model
        # saved_search = SavedSearch(
        #     id=search_id,
        #     user_id=user_id,
        #     name=name,
        #     criteria=criteria,
        #     alert_enabled=enable_alert,
        #     created_at=datetime.utcnow()
        # )
        # db.add(saved_search)
        # await db.commit()
        
        logger.info(f"Search saved: {name} for user {user_id}")
        
        return {
            "id": search_id,
            "name": name,
            "criteria": criteria,
            "alert_enabled": enable_alert,
            "created_at": datetime.utcnow()
        }
    
    @staticmethod
    async def get_saved_searches(db: AsyncSession, user_id: uuid.UUID) -> List[Dict[str, Any]]:
        """Get user's saved searches"""
        
        # In production, query from database
        # if you have a SavedSearch model:
        # result = await db.execute(
        #     select(SavedSearch).where(SavedSearch.user_id == user_id)
        # )
        # saved_searches = result.scalars().all()
        # return [{
        #     "id": s.id,
        #     "name": s.name,
        #     "criteria": s.criteria,
        #     "alert_enabled": s.alert_enabled,
        #     "created_at": s.created_at,
        #     "last_used": s.last_used
        # } for s in saved_searches]
        
        # For now, return mock data
        return [
            {
                "id": uuid.uuid4(),
                "name": "3 BHK in Kondapur",
                "criteria": {
                    "location": "Kondapur",
                    "bedrooms": 3,
                    "min_price": 5000000,
                    "max_price": 10000000
                },
                "alert_enabled": True,
                "created_at": datetime.utcnow() - timedelta(days=5),
                "last_used": datetime.utcnow() - timedelta(hours=2)
            },
            {
                "id": uuid.uuid4(),
                "name": "Commercial plots in Gachibowli",
                "criteria": {
                    "location": "Gachibowli",
                    "property_type": "commercial",
                    "max_price": 20000000
                },
                "alert_enabled": False,
                "created_at": datetime.utcnow() - timedelta(days=12),
                "last_used": datetime.utcnow() - timedelta(days=3)
            }
        ]
    
    @staticmethod
    async def compare_properties(db: AsyncSession, property_ids: List[uuid.UUID]) -> List[Dict[str, Any]]:
        """Compare multiple properties side by side"""
        
        if len(property_ids) > 5:
            property_ids = property_ids[:5]
        
        result = await db.execute(
            select(PropertyListing).where(
                PropertyListing.id.in_(property_ids),
                PropertyListing.status == ListingStatus.APPROVED.value
            )
        )
        properties = result.scalars().all()
        
        compared_properties = []
        for prop in properties:
            # Get seller info
            seller_result = await db.execute(
                select(User).where(User.id == prop.seller_id)
            )
            seller = seller_result.scalar_one_or_none()
            
            compared_properties.append({
                "id": prop.id,
                "title": f"{prop.property_category.title()} in {prop.village}",
                "price": prop.expected_price,
                "area": (
                    prop.total_area_sqft
                    or (prop.total_area_acres * 43560 if prop.total_area_acres else 0)
                ),
                "bedrooms": prop.bedrooms or 0,
                "bathrooms": prop.bathrooms or 0,
                "verification_score": random.randint(60, 100),
                "location": f"{prop.village}, {prop.district}",
                "image": prop.photos[0] if prop.photos else None
            })
        
        return compared_properties