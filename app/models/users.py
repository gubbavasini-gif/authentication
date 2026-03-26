import uuid
import enum

from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    Text,
    Date,
    ForeignKey,
    Float
)

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from sqlalchemy.types import JSON

from app.core.database import Base


# =====================================================
# ENUMS
# =====================================================

class UserType(str, enum.Enum):
    BUYER = "buyer"
    SELLER = "seller"
    AGENT = "agent"
    BUILDER = "builder"
    ADMIN = "admin"


class AccountStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    PENDING_VERIFICATION = "pending_verification"
    PARTIALLY_VERIFIED = "partially_verified"


# =====================================================
# USER MODEL
# =====================================================

class User(Base):

    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # =============================
    # CONTACT INFO
    # =============================

    phone = Column(String(15), unique=True, nullable=False, index=True)
    phone_country_code = Column(String(5), nullable=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=True)

    # =============================
    # USER TYPE
    # =============================

    user_type = Column(String(20), nullable=False, default=UserType.BUYER.value)

    # =============================
    # PROFILE INFO
    # =============================

    full_name = Column(String(255), nullable=True)
    profile_photo_url = Column(Text, nullable=True)
    date_of_birth = Column(Date, nullable=True)
    gender = Column(String(10), nullable=True)

    # =============================
    # VERIFICATION
    # =============================

    is_email_verified = Column(Boolean, default=False)
    is_phone_verified = Column(Boolean, default=False)
    email_verified_at = Column(DateTime, nullable=True)
    phone_verified_at = Column(DateTime, nullable=True)

    # =============================
    # ACCOUNT STATUS
    # =============================

    account_status = Column(
        String(20),
        default=AccountStatus.PENDING_VERIFICATION.value
    )

    is_active = Column(Boolean, default=True)

    # =============================
    # SUSPENSION INFO
    # =============================

    suspension_reason = Column(Text, nullable=True)

    suspended_at = Column(DateTime, nullable=True)

    suspended_by = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=True
    )

    # =============================
    # TIMESTAMPS
    # =============================

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )

    last_login_at = Column(DateTime(timezone=True), nullable=True)
    deleted_at = Column(DateTime(timezone=True), nullable=True)

    # =============================
    # EXTRA
    # =============================

    average_rating = Column(Float, default=0)
    total_reviews = Column(Integer, default=0)
    total_deals_closed = Column(Integer, default=0)
    badges = Column(JSON, default=list)
    company_name = Column(String(255), nullable=True)

    # =============================
    # RELATIONSHIPS ✅ FIXED
    # =============================

    # Property Listings (Seller)
    properties = relationship(
    "PropertyListing",
    back_populates="seller",
    foreign_keys="PropertyListing.seller_id",   # ✅ IMPORTANT FIX
    cascade="all, delete-orphan"
 )

    # Agreements (Buyer)
    buyer_agreements = relationship(
        "Agreement",
        foreign_keys="Agreement.buyer_user_id",
        back_populates="buyer"
    )

    # Agreements (Seller)
    seller_agreements = relationship(
        "Agreement",
        foreign_keys="Agreement.seller_user_id",
        back_populates="seller"
    )

    # =============================
    # REPRESENTATION
    # =============================

    def __repr__(self):
        return f"<User(id={self.id}, phone={self.phone}, email={self.email})>"