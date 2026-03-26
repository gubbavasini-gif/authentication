import uuid
from datetime import datetime

from sqlalchemy import Column, String, Boolean, TIMESTAMP, Integer
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class PropertyDocuments(Base):
    __tablename__ = "property_documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    property_id = Column(UUID(as_uuid=True), nullable=False)

    document_type = Column(String(50), nullable=False)

    document_url = Column(String, nullable=False)
    document_name = Column(String)

    file_size_bytes = Column(Integer)

    # verification info
    is_verified = Column(Boolean, default=False)
    verified_by = Column(String)
    verified_at = Column(TIMESTAMP)

    # audit
    uploaded_at = Column(TIMESTAMP, default=datetime.utcnow)
    uploaded_by = Column(UUID(as_uuid=True))