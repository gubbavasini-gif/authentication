from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey, Integer, Float, Date, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid
from app.core.database import Base
import enum


# ========== ENUMS ==========

class PropertyCategory(str, enum.Enum):
    RESIDENTIAL = "residential"
    COMMERCIAL = "commercial"
    AGRICULTURAL = "agricultural"
    INDUSTRIAL = "industrial"
    LAND = "land"
    PLOT = "plot"


class ListingStatus(str, enum.Enum):
    DRAFT = "draft"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    SOLD = "sold"


class VerificationStatus(str, enum.Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"


class ZoneType(str, enum.Enum):
    HMDA = "hmda"
    GHMC = "ghmc"
    DTCP = "dtcp"
    OTHER = "other"


# ========== MAIN PROPERTY LISTING TABLE ==========

class PropertyListing(Base):
    __tablename__ = "property_listings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    seller_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # Basic Info
    property_category = Column(String(50), nullable=False)
    property_subtype = Column(String(50), nullable=True)

    # Location
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    address = Column(Text, nullable=False)
    village = Column(String(100), nullable=False)
    mandal = Column(String(100), nullable=False)
    district = Column(String(100), nullable=False)
    state = Column(String(50), nullable=False)
    pincode = Column(String(10), nullable=True)
    landmark = Column(String(255), nullable=True)
    zone_type = Column(String(50), nullable=True)

    # Land Details
    survey_number = Column(String(50), nullable=True, index=True)
    sub_survey_number = Column(String(50), nullable=True)
    total_area_sqft = Column(Float, nullable=True)
    total_area_acres = Column(Float, nullable=True)
    built_up_area = Column(Float, nullable=True)
    land_use = Column(String(50), nullable=True)
    soil_type = Column(String(50), nullable=True)
    water_availability = Column(String(50), nullable=True)
    road_access = Column(Boolean, default=False)
    road_width = Column(Float, nullable=True)
    is_corner_plot = Column(Boolean, default=False)

    # Building Details
    bedrooms = Column(Integer, nullable=True)
    bathrooms = Column(Integer, nullable=True)
    balconies = Column(Integer, nullable=True)
    furnishing = Column(String(50), nullable=True)
    floors = Column(Integer, nullable=True)
    property_age = Column(Integer, nullable=True)
    condition = Column(String(50), nullable=True)

    # Pricing
    expected_price = Column(Float, nullable=True)
    price_per_sqft = Column(Float, nullable=True)
    price_per_acre = Column(Float, nullable=True)
    is_negotiable = Column(Boolean, default=True)
    payment_terms = Column(Text, nullable=True)
    possession_status = Column(String(50), nullable=True)
    possession_date = Column(Date, nullable=True)

    # Media
    photos = Column(JSON, nullable=True)
    videos = Column(JSON, nullable=True)
    floor_plans = Column(JSON, nullable=True)
    drone_footage = Column(JSON, nullable=True)
    amenities = Column(JSON, nullable=True)

    # Legal Documents
    legal_documents = Column(JSON, nullable=True)

    # Status
    status = Column(String(50), default=ListingStatus.DRAFT.value)
    verification_status = Column(String(50), default=VerificationStatus.PENDING.value)
    rejection_reason = Column(Text, nullable=True)

    # Verification
    verified_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    verified_at = Column(DateTime, nullable=True)
    published_at = Column(DateTime, nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    submitted_at = Column(DateTime, nullable=True)

    # ======================
    # RELATIONSHIPS
    # ======================

    seller = relationship("User", foreign_keys=[seller_id], backref="listings")
    verifier = relationship("User", foreign_keys=[verified_by])

    documents = relationship(
        "ListingDocument",
        back_populates="listing",
        cascade="all, delete-orphan"
    )

    history = relationship(
        "ListingHistory",
        back_populates="listing",
        cascade="all, delete-orphan"
    )

    # ✅ NEW FIX (IMPORTANT)
    agreements = relationship(
        "Agreement",
        back_populates="listing",
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<PropertyListing(id={self.id}, category={self.property_category}, status={self.status})>"


# ========== LISTING DOCUMENTS TABLE ==========

class ListingDocument(Base):
    __tablename__ = "listing_documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    listing_id = Column(UUID(as_uuid=True), ForeignKey("property_listings.id", ondelete="CASCADE"), nullable=False)

    document_type = Column(String(50), nullable=False)
    document_url = Column(Text, nullable=False)
    file_name = Column(String(255), nullable=False)
    file_size_bytes = Column(Integer, nullable=True)
    mime_type = Column(String(100), nullable=True)

    document_metadata = Column(JSON, nullable=True)

    is_verified = Column(Boolean, default=False)
    verified_at = Column(DateTime, nullable=True)
    verified_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())

    listing = relationship("PropertyListing", back_populates="documents")
    verifier = relationship("User", foreign_keys=[verified_by])


# ========== LISTING HISTORY TABLE ==========

class ListingHistory(Base):
    __tablename__ = "listing_history"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    listing_id = Column(UUID(as_uuid=True), ForeignKey("property_listings.id", ondelete="CASCADE"), nullable=False)

    action = Column(String(50), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(Text, nullable=True)
    details = Column(JSON, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    listing = relationship("PropertyListing", back_populates="history")
    user = relationship("User", foreign_keys=[user_id])
    
    def __repr__(self):
        return f"<ListingHistory(id={self.id}, action={self.action}, listing={self.listing_id})>"
