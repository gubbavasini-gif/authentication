import uuid
from sqlalchemy import Column, String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class AuditTrail(Base):
    __tablename__ = "audit_trails"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    agreement_id = Column(
        UUID(as_uuid=True),
        ForeignKey("agreements.id"),
        nullable=False
    )

    action = Column(String, nullable=False)

    # ✅ Must match back_populates in Agreement
    agreement = relationship(
        "Agreement",
        back_populates="audit_trails"
    )