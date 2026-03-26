import uuid
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.core.database import Base


class AgreementVersion(Base):
    __tablename__ = "agreement_versions"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    agreement_id = Column(
        UUID(as_uuid=True),
        ForeignKey("agreements.id", ondelete="CASCADE"),
        nullable=False
    )

    version_number = Column(
        Integer,
        nullable=False
    )

    docx_path = Column(
        String,
        nullable=False
    )

    pdf_path = Column(
        String,
        nullable=False
    )

    file_hash = Column(
        String,
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    agreement = relationship(
        "Agreement",
        back_populates="versions"
    )