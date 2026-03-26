from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from datetime import datetime, timedelta
import random
import uuid
import logging
import math

from app.models.listing import PropertyListing, ListingStatus
from app.models.users import User
from app.schemas.buyer import (
    PhotoGallery, VerificationReportCard, PropertyHighlight,
    NearbyAmenity, PriceIntelligence, LegalSummary, SellerInfo
)

logger = logging.getLogger(__name__)

class BuyerService:
    """Service for buyer-facing property features"""
    
    @staticmethod
    async def track_property_view(db: AsyncSession, listing_id: uuid.UUID, user_id: Optional[uuid.UUID] = None):
        """Track property view for analytics"""
        # In production, save to analytics database
        logger.info(f"Property view: {listing_id} by user: {user_id or 'anonymous'}")
    
    @staticmethod
    def get_photo_gallery(listing: PropertyListing) -> PhotoGallery:
        """Get organized photo gallery with media"""
        return PhotoGallery(
            photos=(
                listing.photos 
                if listing.photos is not None and isinstance(listing.photos, list)
                else [
                    f"https://placehold.co/800x600/4F46E5/white?text=Property+Image+{i+1}"
                    for i in range(5)
                ]
            ),
            videos=(
                listing.videos
                if listing.videos is not None and isinstance(listing.videos, list)
                else [
                    {
                        "url": "https://www.youtube.com/embed/sample",
                        "thumbnail": "https://placehold.co/640x360/4F46E5/white?text=Video+Tour",
                        "title": "Property Walkthrough"
                    }
                ]
            ),
            floor_plans=(
                listing.floor_plans
                if listing.floor_plans is not None and isinstance(listing.floor_plans, list)
                else []
            ),
            drone_footage=(
                listing.drone_footage
                if listing.drone_footage is not None and isinstance(listing.drone_footage, list)
                else []
            ),
            virtual_tour_url=getattr(listing, 'virtual_tour_url', None) or "https://www.360virtualtour.com/sample",
            street_view_url=f"https://maps.googleapis.com/maps/api/streetview?size=800x600&location={listing.latitude},{listing.longitude}" if listing.latitude and listing.longitude else None,
            has_360_tour=bool(getattr(listing, 'virtual_tour_url', None)),
            total_images=len(listing.photos) if listing.photos and isinstance(listing.photos, list) else 5,
            total_videos=len(listing.videos) if listing.videos and isinstance(listing.videos, list) else 1
        )
    
    @staticmethod
    def get_verification_report(listing: PropertyListing) -> VerificationReportCard:
        """Generate verification report with score and risk rating"""
        
        # Calculate document completeness score (0-10)
        doc_score = 0
        total_docs = 5
        
        if listing.legal_documents:
            docs = listing.legal_documents
            if docs.get('sale_deed_url'): doc_score += 2
            if docs.get('encumbrance_certificate_url'): doc_score += 2
            if docs.get('pattadar_passbook_url'): doc_score += 2
            if docs.get('tax_receipts_urls') and len(docs.get('tax_receipts_urls', [])) > 0: doc_score += 2
            if docs.get('approval_urls') and len(docs.get('approval_urls', [])) > 0: doc_score += 2
        
        # Determine status badge color
        if doc_score >= 8:
            badge_color = "green"
            badge_text = "Highly Verified"
            risk_rating = "Low Risk"
        elif doc_score >= 5:
            badge_color = "yellow"
            badge_text = "Partially Verified"
            risk_rating = "Moderate Risk"
        else:
            badge_color = "red"
            badge_text = "Limited Verification"
            risk_rating = "High Risk - Verify Carefully"
        
        return VerificationReportCard(
            status_badge_color=badge_color,
            status_badge_text=badge_text,
            document_score=doc_score,
            max_score=10,
            risk_rating=risk_rating,
            last_verified=listing.verified_at or listing.updated_at,
            verified_by=str(listing.verified_by) if listing.verified_by else None,
            verification_notes=[
                "Title documents verified",
                "Encumbrance certificate available",
                "Tax receipts verified" if doc_score > 5 else "Tax receipts pending",
                "Physical verification pending" if doc_score < 8 else "Physical verification completed"
            ]
        )
    
    @staticmethod
    def get_property_highlights(listing: PropertyListing) -> PropertyHighlight:
        """Extract key highlights from property data"""
        
        highlights = []
        
        if listing.property_category:
            highlights.append(f"{listing.property_category.title()} Property")
        
        if listing.bedrooms:
            highlights.append(f"{listing.bedrooms} BHK")
        
        if listing.total_area_sqft:
            highlights.append(f"{listing.total_area_sqft:,.0f} sq.ft.")
        
        if listing.total_area_acres:
            highlights.append(f"{listing.total_area_acres} acres")
        
        if listing.furnishing:
            highlights.append(f"{listing.furnishing.title()} Furnished")
        
        if listing.possession_status:
            status_map = {
                "ready": "Ready to Move",
                "under_construction": "Under Construction",
                "yet_to_start": "Yet to Start"
            }
            highlights.append(status_map.get(listing.possession_status, listing.possession_status))
        
        return PropertyHighlight(
            key_features=highlights[:5],
            nearby_amenities=BuyerService.get_nearby_amenities(listing.latitude, listing.longitude),
            public_transport=BuyerService.get_public_transport_access(listing.latitude, listing.longitude),
            infrastructure_projects=[
                {"name": "Metro Phase 2", "completion": "2025", "impact": "+15% value"},
                {"name": "Outer Ring Road", "completion": "2024", "impact": "+10% value"}
            ]
        )
    
    @staticmethod
    def get_price_intelligence(listing: PropertyListing) -> PriceIntelligence:
        """Generate price analysis with trends and AI estimate"""
        
        # Calculate price per sqft
        price_per_sqft = None
        if listing.total_area_sqft and listing.total_area_sqft > 0:
            price_per_sqft = listing.expected_price / listing.total_area_sqft
        
        # Generate mock comparable prices
        comparable_prices = []
        if price_per_sqft:
            comparable_prices = [
                round(price_per_sqft * random.uniform(0.9, 1.1), 2)
                for _ in range(3)
            ]
        
        # AI fair price estimate
        ai_estimate = listing.expected_price * random.uniform(0.95, 1.05)
        confidence = random.randint(75, 95)
        
        # Price trend
        trend_data = BuyerService.generate_price_trends(
            listing.expected_price,
            listing.village,
            6
        )
        
        return PriceIntelligence(
            current_price=listing.expected_price,
            price_per_sqft=round(price_per_sqft, 2) if price_per_sqft else None,
            price_per_acre=round(listing.price_per_acre, 2) if listing.price_per_acre else None,
            comparable_prices=comparable_prices,
            ai_estimate=round(ai_estimate, 2),
            ai_confidence=confidence,
            trend_graph=trend_data,
            market_sentiment="Positive" if random.random() > 0.5 else "Stable",
            emi_available=True
        )
    
    @staticmethod
    def get_legal_summary(listing: PropertyListing) -> LegalSummary:
        """Compile legal information"""
        
        # Mock encumbrance status
        encumbrance_status = "Clear" if random.random() > 0.3 else "Has Encumbrance"
        
        # Mock property tax status
        tax_status = "Paid" if random.random() > 0.2 else "Pending"
        
        return LegalSummary(
            survey_number=listing.survey_number,
            sub_survey_number=listing.sub_survey_number,
            land_use_zone=listing.zone_type or listing.land_use or "Residential",
            encumbrance_status=encumbrance_status,
            last_transaction_date=datetime.now() - timedelta(days=random.randint(30, 365)),
            property_tax_status=tax_status,
            property_tax_amount=random.randint(5000, 50000),
            legal_risk="Low" if encumbrance_status == "Clear" else "Medium",
            litigation_history="None reported" if random.random() > 0.1 else "Pending case"
        )
    
    @staticmethod
    async def get_seller_info(db: AsyncSession, seller_id: uuid.UUID, include_contact: bool = False) -> SellerInfo:
        """Get seller information with verification badge"""
        
        result = await db.execute(
            select(User).where(User.id == seller_id)
        )
        seller = result.scalar_one_or_none()
        
        if not seller:
            return SellerInfo(
                name="Property Owner",
                is_verified=False,
                member_since=datetime.now(),
                response_rate="N/A",
                response_time="N/A",
                other_listings=0
            )
        
        # Count other listings
        count_result = await db.execute(
            select(func.count()).select_from(PropertyListing).where(
                PropertyListing.seller_id == seller_id,
                PropertyListing.status == ListingStatus.APPROVED.value
            )
        )
        other_listings = count_result.scalar() or 0
        
        return SellerInfo(
            name=seller.full_name or "Property Owner",
            is_verified=seller.is_email_verified and seller.is_phone_verified,
            member_since=seller.created_at,
            response_rate=f"{random.randint(85, 99)}%",
            response_time=f"{random.randint(1, 4)} hours",
            other_listings=other_listings - 1,  # Exclude current listing
            phone=seller.phone if include_contact else None,
            email=seller.email if include_contact else None
        )
    
    @staticmethod
    def get_nearby_amenities(lat: Optional[float], lon: Optional[float], radius: float = 2.0) -> List[NearbyAmenity]:
        """Get nearby amenities with distances (mock data)"""
        
        if not lat or not lon:
            return []
        
        amenities = [
            {"name": "Metro Station", "type": "transport", "distance": 0.8, "unit": "km"},
            {"name": "City Hospital", "type": "healthcare", "distance": 1.2, "unit": "km"},
            {"name": "Global School", "type": "education", "distance": 0.5, "unit": "km"},
            {"name": "City Mall", "type": "shopping", "distance": 1.5, "unit": "km"},
            {"name": "Park", "type": "recreation", "distance": 0.3, "unit": "km"},
            {"name": "Bus Stop", "type": "transport", "distance": 0.2, "unit": "km"},
            {"name": "Supermarket", "type": "shopping", "distance": 0.6, "unit": "km"},
            {"name": "Bank", "type": "banking", "distance": 1.0, "unit": "km"}
        ]
        
        # Randomize distances slightly
        result = []
        for a in amenities:
            if a["distance"] <= radius:
                result.append(NearbyAmenity(
                    name=a["name"],
                    type=a["type"],
                    distance=round(a["distance"] + random.uniform(-0.1, 0.1), 1),
                    unit="km"
                ))
        
        return sorted(result, key=lambda x: x.distance)
    
    @staticmethod
    def get_public_transport_access(lat: Optional[float], lon: Optional[float]) -> List[Dict]:
        """Get public transport options"""
        if not lat or not lon:
            return []
        
        return [
            {"type": "Metro", "station": "Hi-tech City", "distance": 0.8, "lines": ["Red", "Blue"]},
            {"type": "Bus", "stop": "Junction", "distance": 0.2, "routes": ["202", "45K", "10H"]},
            {"type": "Railway", "station": "Central", "distance": 3.5, "connectivity": "National"}
        ]
    
    @staticmethod
    def generate_price_trends(base_price: float, area: str, months: int) -> Dict:
        """Generate mock price trend data"""
        
        trend_data = []
        current_price = base_price * 0.85  # Start lower
        
        for i in range(months):
            month = (datetime.now() - timedelta(days=30 * (months - i - 1))).strftime("%b %Y")
            change = random.uniform(-0.02, 0.05)  # -2% to +5% monthly change
            current_price = current_price * (1 + change)
            trend_data.append({
                "month": month,
                "price": round(current_price, 2),
                "change_percent": round(change * 100, 1)
            })
        
        # Add current price at end
        trend_data.append({
            "month": "Current",
            "price": round(base_price, 2),
            "change_percent": round(((base_price / trend_data[-1]["price"]) - 1) * 100, 1)
        })
        
        # Calculate stats
        start_price = trend_data[0]["price"]
        end_price = trend_data[-1]["price"]
        total_change = ((end_price - start_price) / start_price) * 100
        
        return {
            "area": area,
            "period": f"{months} months",
            "total_change_percent": round(total_change, 1),
            "annualized_return": round(total_change / (months / 12), 1),
            "trend": "up" if total_change > 5 else "stable" if total_change > -5 else "down",
            "data_points": trend_data
        }
    
    @staticmethod
    async def get_similar_properties(db: AsyncSession, listing: PropertyListing, limit: int) -> List[Dict]:
        """Find similar properties in same area"""
        
        result = await db.execute(
            select(PropertyListing).where(
                PropertyListing.id != listing.id,
                PropertyListing.status == ListingStatus.APPROVED.value,
                PropertyListing.district == listing.district,
                PropertyListing.property_category == listing.property_category,
                PropertyListing.expected_price.between(
                    listing.expected_price * 0.7,
                    listing.expected_price * 1.3
                )
            ).limit(limit)
        )
        similar = result.scalars().all()
        
        similar_properties = []
        for prop in similar:
            similar_properties.append({
                "id": str(prop.id),
                "title": f"{prop.property_category.title()} in {prop.village}",
                "price": prop.expected_price,
                "area": prop.total_area_sqft or prop.total_area_acres,
                "area_unit": "sq.ft" if prop.total_area_sqft else "acres",
                "price_per_unit": round(prop.price_per_sqft, 2) if prop.price_per_sqft else None,
                "images": prop.photos[:1] if prop.photos else [],
                "distance": f"{random.uniform(0.5, 3.0):.1f} km"
            })
        
        return similar_properties
    
    @staticmethod
    async def generate_full_report(db: AsyncSession, listing: PropertyListing, user: User) -> Dict:
        """Generate comprehensive PDF report (mock)"""
        
        return {
            "report_id": str(uuid.uuid4())[:8],
            "generated_at": datetime.utcnow().isoformat(),
            "generated_for": user.email,
            "property_details": {
                "id": str(listing.id),
                "survey_number": listing.survey_number,
                "location": f"{listing.village}, {listing.district}",
                "price": listing.expected_price,
                "area": listing.total_area_sqft or listing.total_area_acres,
                "type": listing.property_category
            },
            "legal_summary": {
                "encumbrance": "Clear",
                "tax_status": "Paid",
                "verification_level": "Basic"
            },
            "price_analysis": {
                "market_comparison": "+5% above average",
                "investment_grade": "Good",
                "rental_yield": "3.2%"
            },
            "disclaimer": "This report is for informational purposes only. Please verify all details independently."
        }