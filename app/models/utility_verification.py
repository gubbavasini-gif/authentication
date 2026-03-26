import uuid
from sqlalchemy import Column, String, DATE, DECIMAL, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.sql import func

from app.core.database import Base


class UtilityVerification(Base):
    __tablename__ = "utility_verification"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    verification_request_id = Column(UUID(as_uuid=True), nullable=False)
    property_id = Column(UUID(as_uuid=True), nullable=False)

    electricity_service_number = Column(String(100))
    electricity_provider = Column(String(50))
    electricity_connection_status = Column(String(30))
    sanctioned_load_kw = Column(DECIMAL(10, 2))
    connection_type = Column(String(30))
    electricity_pending_dues = Column(DECIMAL(10, 2))
    last_bill_date = Column(DATE)

    water_service_number = Column(String(100))
    water_provider = Column(String(50))
    water_connection_status = Column(String(30))
    water_pending_dues = Column(DECIMAL(10, 2))

    overall_utility_status = Column(String(30))

    flags = Column(ARRAY(String))

    verified_at = Column(TIMESTAMP, server_default=func.now())