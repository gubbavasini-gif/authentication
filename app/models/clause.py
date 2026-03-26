import uuid
from sqlalchemy import Column, String, Boolean, Integer, DateTime, Text, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.core.database import Base


class Clause(Base):
    __tablename__ = "clauses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    clause_type = Column(String, nullable=False)
    state = Column(String, nullable=False)
    clause_text = Column(Text, nullable=False)   # Changed to Text
    priority = Column(Integer, nullable=False)

    is_required = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        Index("idx_clause_state", "state"),
    )