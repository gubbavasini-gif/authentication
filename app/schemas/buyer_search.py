from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
import uuid
 
class PropertyType(str, Enum):
    RESIDENTIAL = "residential"
    COMMERCIAL = "commercial"
    AGRICULTURAL = "agricultural"
    INDUSTRIAL = "industrial"
    LAND = "land"
    PLOT = "plot"
    ALL = "all"
 
class SortBy(str, Enum):
    RELEVANCE = "relevance"
    PRICE_LOW_TO_HIGH = "price_asc"
    PRICE_HIGH_TO_LOW = "price_desc"
    NEWEST = "newest"
    AREA_LOW_TO_HIGH = "area_asc"
    AREA_HIGH_TO_LOW = "area_desc"
 
class ViewType(str, Enum):
    LIST = "list"
    MAP = "map"
    HEATMAP = "heatmap"
 
# ========== SEARCH REQUEST ==========
 
class BuyerSearchRequest(BaseModel):
    # Location
    location: str = Field(..., description="City/area/landmark to search")
    latitude: Optional[float] = Field(None, description="For geospatial search")
    longitude: Optional[float] = Field(None, description="For geospatial search")
    radius_km: float = Field(5.0, description="Search radius in kilometers")
   
    # Budget
    min_price: Optional[float] = Field(None, description="Minimum price in INR")
    max_price: Optional[float] = Field(None, description="Maximum price in INR")
   
    # Property details
    property_type: PropertyType = PropertyType.ALL
    bedrooms: Optional[int] = Field(None, description="Number of bedrooms")
   
    # Area fields - sqft
    min_area_sqft: Optional[float] = Field(None, description="Minimum area in sq.ft")
    max_area_sqft: Optional[float] = Field(None, description="Maximum area in sq.ft")
   
    # Area fields - acres (if you need both)
    min_area_acres: Optional[float] = Field(None, description="Minimum area in acres")
    max_area_acres: Optional[float] = Field(None, description="Maximum area in acres")
   
    # Verification filters
    verified_owners_only: bool = False
    clear_title_only: bool = False
    rera_approved_only: bool = False
    bank_loan_ready_only: bool = False
   
    # Pagination & sorting
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)
    sort_by: SortBy = SortBy.RELEVANCE
   
    # Optional: Add validator to convert between units if needed
    @validator('min_area_acres', always=True)
    def validate_min_area_acres(cls, v, values):
        if v is not None and 'min_area_sqft' in values and values['min_area_sqft'] is not None:
            # You might want to add logic here to handle both units
            pass
        return v
 
# ========== SEARCH RESPONSE ==========
 
class PropertyCard(BaseModel):
    id: uuid.UUID
    title: str
    property_type: str
    location: str
    address: str
    village: str
    district: str
    price: float
    price_per_sqft: Optional[float] = None
    area_sqft: Optional[float] = None
    area_acres: Optional[float] = None
    bedrooms: Optional[int] = None
    bathrooms: Optional[int] = None
   
    # Verification badges
    is_verified_owner: bool
    is_clear_title: bool
    is_rera_approved: bool
    is_bank_loan_ready: bool
    verification_score: int  # 0-100
   
    # Media
    primary_image: Optional[str] = None
    image_count: int = 0
   
    # Geo
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    distance_km: Optional[float] = None
   
    # Timestamp
    listed_at: datetime
   
    class Config:
        from_attributes = True
 
class MapMarker(BaseModel):
    id: uuid.UUID
    latitude: float
    longitude: float
    price: float
    property_type: str
    verification_score: int
    cluster_id: Optional[str] = None
 
class PriceHeatmapPoint(BaseModel):
    latitude: float
    longitude: float
    price_per_sqft: float
    intensity: float  # 0-1
 
class SearchResult(BaseModel):
    total_count: int
    page: int
    page_size: int
    total_pages: int
    properties: List[PropertyCard]
   
    # For map view
    map_markers: Optional[List[MapMarker]] = None
   
    # For heatmap view
    heatmap_data: Optional[List[PriceHeatmapPoint]] = None
   
    # Aggregations
    price_range: Dict[str, float] = {
        "min": 0,
        "max": 0,
        "avg": 0
    }
    property_type_counts: Dict[str, int] = {}
    verification_counts: Dict[str, int] = {}
 
class SavedSearchResponse(BaseModel):
    id: uuid.UUID
    name: str
    criteria: Dict[str, Any]
    alert_enabled: bool
    created_at: datetime
    last_used: Optional[datetime] = None
 
class CompareProperty(BaseModel):
    id: uuid.UUID
    title: str
    price: float
    area: float
    bedrooms: int
    bathrooms: int
    verification_score: int
    location: str
    image: Optional[str] = None
 