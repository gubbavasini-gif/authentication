from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from enum import Enum
import uuid

# ========== ENUMS ==========

class PropertyCategory(str, Enum):
    RESIDENTIAL = "residential"
    COMMERCIAL = "commercial"
    AGRICULTURAL = "agricultural"
    INDUSTRIAL = "industrial"
    LAND = "land"
    PLOT = "plot"

class ResidentialSubType(str, Enum):
    APARTMENT = "apartment"
    VILLA = "villa"
    INDEPENDENT_HOUSE = "independent_house"
    PLOT = "plot"

class CommercialSubType(str, Enum):
    OFFICE = "office"
    SHOP = "shop"
    WAREHOUSE = "warehouse"
    SHOWROOM = "showroom"

class ListingStatus(str, Enum):
    DRAFT = "draft"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    SOLD = "sold"

class VerificationStatus(str, Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"

# ========== DATA SCHEMAS (No step numbers) ==========

class PropertyTypeData(BaseModel):
    property_category: str
    property_subtype: Optional[str] = None
    
    @validator('property_category')
    def validate_category(cls, v):
        valid_categories = [c.value for c in PropertyCategory]
        if v not in valid_categories:
            raise ValueError(f"Category must be one of: {valid_categories}")
        return v

class LocationData(BaseModel):
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    address: str
    village: str
    mandal: str
    district: str
    state: str = "Telangana"
    pincode: Optional[str] = None
    landmark: Optional[str] = None
    zone_type: Optional[str] = None
    
    @validator('pincode')
    def validate_pincode(cls, v):
        if v and (not v.isdigit() or len(v) != 6):
            raise ValueError('Pincode must be 6 digits')
        return v

class BuildingDetails(BaseModel):
    survey_number: str
    sub_survey_number: Optional[str] = None
    total_area_sqft: float = Field(..., gt=0)
    built_up_area: Optional[float] = Field(None, gt=0)
    bedrooms: Optional[int] = Field(None, ge=0)
    bathrooms: Optional[int] = Field(None, ge=0)
    balconies: Optional[int] = Field(None, ge=0)
    furnishing: Optional[str] = None
    floors: Optional[int] = Field(None, ge=1)
    property_age: Optional[int] = Field(None, ge=0)
    condition: Optional[str] = None
    amenities: List[str] = []
    
    @validator('survey_number')
    def validate_survey_number(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('Survey number cannot be empty')
        return v.strip()

class LandDetails(BaseModel):
    survey_number: str
    sub_survey_number: Optional[str] = None
    total_area_acres: float = Field(..., gt=0)
    total_area_sqft: Optional[float] = Field(None, gt=0)
    land_use: Optional[str] = None
    soil_type: Optional[str] = None
    water_availability: Optional[str] = None
    road_access: bool = False
    road_width: Optional[float] = Field(None, gt=0)
    is_corner_plot: bool = False
    amenities: List[str] = []
    
    @validator('survey_number')
    def validate_survey_number(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('Survey number cannot be empty')
        return v.strip()

class PricingData(BaseModel):
    expected_price: float = Field(..., gt=0)
    is_negotiable: bool = True
    payment_terms: Optional[str] = None
    possession_status: str
    possession_date: Optional[date] = None
    
    @validator('possession_status')
    def validate_possession_status(cls, v):
        valid_statuses = ["ready", "under_construction", "yet_to_start","immediate"]
        if v not in valid_statuses:
            raise ValueError(f"Possession status must be one of: {valid_statuses}")
        return v

class MediaData(BaseModel):
    photos: List[str] = []
    videos: List[str] = []
    floor_plans: List[str] = []
    drone_footage: List[str] = []

# ========== DOCUMENT UPLOAD RESPONSES ==========

class DocumentUploadResponse(BaseModel):
    success: bool
    message: str
    file_url: str
    document_type: str

# ========== LISTING RESPONSES ==========

class ListingBase(BaseModel):
    id: uuid.UUID
    seller_id: uuid.UUID
    status: str
    verification_status: str
    created_at: datetime
    updated_at: datetime

class ListingResponse(ListingBase):
    property_category: Optional[str] = None
    property_subtype: Optional[str] = None
    address: Optional[str] = None
    village: Optional[str] = None
    district: Optional[str] = None
    expected_price: Optional[float] = None
    
    class Config:
        from_attributes = True

class ListingDetailResponse(ListingBase):
    # Property Type
    property_category: Optional[str] = None
    property_subtype: Optional[str] = None
    
    # Location
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    address: Optional[str] = None
    village: Optional[str] = None
    mandal: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    landmark: Optional[str] = None
    zone_type: Optional[str] = None
    
    # Legal Documents
    legal_documents: Optional[Dict[str, Any]] = None
    
    # Property Details
    survey_number: Optional[str] = None
    sub_survey_number: Optional[str] = None
    total_area_sqft: Optional[float] = None
    total_area_acres: Optional[float] = None
    built_up_area: Optional[float] = None
    
    # Building specific
    bedrooms: Optional[int] = None
    bathrooms: Optional[int] = None
    balconies: Optional[int] = None
    furnishing: Optional[str] = None
    floors: Optional[int] = None
    
    # Land specific
    land_use: Optional[str] = None
    soil_type: Optional[str] = None
    water_availability: Optional[str] = None
    road_access: bool = False
    road_width: Optional[float] = None
    is_corner_plot: bool = False
    
    # Common
    property_age: Optional[int] = None
    condition: Optional[str] = None
    amenities: List[str] = []
    
    # Pricing
    expected_price: Optional[float] = None
    price_per_sqft: Optional[float] = None
    price_per_acre: Optional[float] = None
    is_negotiable: bool = True
    payment_terms: Optional[str] = None
    possession_status: Optional[str] = None
    possession_date: Optional[date] = None
    
    # Media
    photos: List[str] = []
    videos: List[str] = []
    floor_plans: List[str] = []
    drone_footage: List[str] = []
    
    # Status
    rejection_reason: Optional[str] = None
    published_at: Optional[datetime] = None
    verified_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

# ========== LISTING LIST RESPONSE ==========

class ListingListResponse(BaseModel):
    success: bool
    total: int
    listings: List[ListingResponse]

# ========== CREATE LISTING RESPONSE ==========

class CreateListingResponse(BaseModel):
    success: bool
    message: str
    listing_id: uuid.UUID
    status: str

class LocationData(BaseModel):
    # Removed latitude and longitude - these come from map pinning
    address: str = Field(..., description="Full address of the property")
    village: str = Field(..., description="Village/Locality name")
    mandal: str = Field(..., description="Mandal/Block name")
    district: str = Field(..., description="District name")
    state: str = Field("Telangana", description="State name")
    pincode: Optional[str] = Field(None, description="6-digit pincode")
    landmark: Optional[str] = Field(None, description="Nearby landmark for easy identification")
    zone_type: Optional[str] = Field(None, description="Auto-detected based on location (HMDA/GHMC/DTCP)")
    
    @validator('pincode')
    def validate_pincode(cls, v):
        if v and (not v.isdigit() or len(v) != 6):
            raise ValueError('Pincode must be 6 digits')
        return v
# Add these to your existing listing.py

class SurveySearchRequest(BaseModel):
    survey_number: str = Field(..., description="Survey number to search")
    
    @validator('survey_number')
    def validate_survey_number(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('Survey number cannot be empty')
        return v.strip()
class PublicPropertySearchResponse(BaseModel):
    id: uuid.UUID
    survey_number: str
    sub_survey_number: Optional[str] = None
    village: str
    mandal: str
    district: str
    state: str
    pincode: Optional[str] = None
    property_type: str
    total_area_sqft: Optional[float] = None
    total_area_acres: Optional[float] = None
    expected_price: Optional[float] = None
    
    class Config:
        from_attributes = True
class SearchResultResponse(BaseModel):
    success: bool
    message: str
    total_count: int
    properties: List[PublicPropertySearchResponse] 
    search_criteria: Dict[str, Any]

class SeedPropertyRequest(BaseModel):
    survey_number: str
    sub_survey_number: Optional[str] = None
    village: str
    mandal: str
    district: str
    state: str = "Telangana"
    pincode: Optional[str] = None
    property_type: str
    total_area_acres: Optional[float] = None
    total_area_sqft: Optional[float] = None
    owner_name: Optional[str] = None
    government_value: Optional[float] = None
    market_value: Optional[float] = None
    guidance_value: Optional[float] = None
