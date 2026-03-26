from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid

# ========== PHOTO GALLERY ==========

class PhotoGallery(BaseModel):
    photos: List[str] = Field(default_factory=list)  # ← Changed from "images" to "photos"
    videos: List[Dict[str, str]] = Field(default_factory=list)
    floor_plans: List[str] = Field(default_factory=list)  # ← Add this
    drone_footage: List[str] = Field(default_factory=list)  # ← Add this
    virtual_tour_url: Optional[str] = None
    street_view_url: Optional[str] = None
    has_360_tour: bool = False  # ← Add this
    total_images: int = 0
    total_videos: int = 0
    
    class Config:
        from_attributes = True
# ========== VERIFICATION REPORT CARD ==========

class VerificationReportCard(BaseModel):
    status_badge_color: str  # green/yellow/red
    status_badge_text: str
    document_score: int
    max_score: int = 10
    risk_rating: str
    last_verified: Optional[datetime] = None
    verified_by: Optional[str] = None
    verification_notes: List[str] = []

# ========== NEARBY AMENITIES ==========

class NearbyAmenity(BaseModel):
    name: str
    type: str  # transport, healthcare, education, shopping, recreation, banking
    distance: float
    unit: str = "km"

# ========== PROPERTY HIGHLIGHTS ==========

class PropertyHighlight(BaseModel):
    key_features: List[str]
    nearby_amenities: List[NearbyAmenity]
    public_transport: List[Dict[str, Any]]
    infrastructure_projects: List[Dict[str, str]]

# ========== PRICE INTELLIGENCE ==========

class PriceIntelligence(BaseModel):
    current_price: float
    price_per_sqft: Optional[float] = None
    price_per_acre: Optional[float] = None
    comparable_prices: List[float] = []
    ai_estimate: float
    ai_confidence: int  # 0-100
    trend_graph: Dict[str, Any]
    market_sentiment: str  # Positive, Stable, Negative
    emi_available: bool = True

# ========== LEGAL SUMMARY ==========

class LegalSummary(BaseModel):
    survey_number: str
    sub_survey_number: Optional[str] = None
    land_use_zone: Optional[str] = None
    encumbrance_status: str
    last_transaction_date: Optional[datetime] = None
    property_tax_status: str
    property_tax_amount: Optional[float] = None
    legal_risk: str
    litigation_history: Optional[str] = None

# ========== SELLER INFORMATION ==========

class SellerInfo(BaseModel):
    name: str
    is_verified: bool
    member_since: datetime
    response_rate: str
    response_time: str
    other_listings: int
    phone: Optional[str] = None
    email: Optional[str] = None

# ========== COMPLETE PROPERTY DETAIL RESPONSE ==========

class PropertyDetailResponse(BaseModel):
    id: uuid.UUID
    
    # Section 1
    gallery: PhotoGallery
    
    # Section 2
    verification: VerificationReportCard
    
    # Section 3
    highlights: PropertyHighlight
    
    # Section 4
    price_intelligence: PriceIntelligence
    
    # Section 5
    legal_summary: LegalSummary
    
    # Section 6
    seller_info: SellerInfo
    
    # Section 7 - Action flags
    can_contact: bool
    can_chat: bool
    can_schedule: bool
    can_download_report: bool
    
    # Metadata
    viewed_at: str