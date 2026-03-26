
from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey, Integer, Date, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid
import enum

from app.core.database import Base


# =====================================================
# ENUMS
# =====================================================

class KYCLevel(str, enum.Enum):
    BASIC = "basic"
    PROFESSIONAL = "professional"


class VerificationStatus(str, enum.Enum):
    NOT_STARTED = "not_started"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


# =====================================================
# BASIC KYC TABLE
# =====================================================

class KYCVerification(Base):

    __tablename__ = "kyc_verification"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, unique=True)

    kyc_level = Column(String(20), default=KYCLevel.BASIC.value)

    # Aadhaar
    aadhaar_number = Column(String(12))
    aadhaar_verified = Column(Boolean, default=False)
    aadhaar_verified_at = Column(DateTime)
    aadhaar_document_url = Column(Text)

    # PAN
    pan_number = Column(String(10))
    pan_verified = Column(Boolean, default=False)
    pan_verified_at = Column(DateTime)
    pan_document_url = Column(Text)

    # Status
    verification_status = Column(String(20), default=VerificationStatus.NOT_STARTED.value)
    rejection_reason = Column(Text)

    verified_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    verified_at = Column(DateTime)

    # timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    submitted_at = Column(DateTime)

    # relationships
    professional_kyc = relationship(
        "ProfessionalKYC",
        back_populates="basic_kyc",
        uselist=False,
        cascade="all, delete-orphan"
    )

    documents = relationship(
        "KYCDocument",
        back_populates="kyc",
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<KYCVerification(id={self.id}, user_id={self.user_id}, level={self.kyc_level})>"


# =====================================================
# PROFESSIONAL KYC TABLE
# =====================================================

class ProfessionalKYC(Base):

    __tablename__ = "professional_kyc"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    kyc_id = Column(UUID(as_uuid=True), ForeignKey("kyc_verification.id"), nullable=False, unique=True)

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # RERA
    rera_license_number = Column(String(100))
    rera_state = Column(String(5))

    rera_verified = Column(Boolean, default=False)
    rera_verified_at = Column(DateTime)

    rera_expiry_date = Column(Date)
    rera_document_url = Column(Text)

    # GST
    gst_number = Column(String(20))

    gst_verified = Column(Boolean, default=False)
    gst_verified_at = Column(DateTime)

    gst_document_url = Column(Text)

    # Company (builders)
    company_registration_number = Column(String(50))
    company_name = Column(String(255))

    company_reg_verified = Column(Boolean, default=False)
    company_reg_verified_at = Column(DateTime)

    company_reg_document_url = Column(Text)

    verification_status = Column(String(20), default=VerificationStatus.NOT_STARTED.value)

    rejection_reason = Column(Text)

    verified_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    verified_at = Column(DateTime)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    submitted_at = Column(DateTime)

    basic_kyc = relationship("KYCVerification", back_populates="professional_kyc")

    def __repr__(self):
        return f"<ProfessionalKYC(id={self.id}, user_id={self.user_id})>"


# =====================================================
# DOCUMENT STORAGE TABLE
# =====================================================

class KYCDocument(Base):

    __tablename__ = "kyc_documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    kyc_id = Column(UUID(as_uuid=True), ForeignKey("kyc_verification.id"), nullable=False)

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    document_type = Column(String(50))

    document_url = Column(Text)

    file_name = Column(String(255))

    file_size_bytes = Column(Integer)

    mime_type = Column(String(100))

    document_metadata = Column(JSON)

    # OCR fields
    ocr_extracted_data = Column(JSON)
    ocr_confidence_score = Column(String)

    # Fraud detection
    fraud_check_status = Column(String(20))

    # verification
    is_verified = Column(Boolean, default=False)

    verified_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))

    verified_at = Column(DateTime)

    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())

    kyc = relationship("KYCVerification", back_populates="documents")

    def __repr__(self):
        return f"<KYCDocument(id={self.id}, type={self.document_type}, user_id={self.user_id})>"

