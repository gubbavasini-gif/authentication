import uuid
from sqlalchemy import Column, String, Integer, Boolean, Text, DECIMAL, Date, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from app.core.database import Base


class BuilderProjects(Base):
    __tablename__ = "builder_projects"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    builder_id = Column(UUID(as_uuid=True))

    project_name = Column(String(255))
    project_type = Column(String(50))

    description = Column(Text)

    rera_number = Column(String(100))
    rera_registration_date = Column(Date)
    rera_expiry_date = Column(Date)

    address = Column(Text)
    location = Column(Text)  # GEOGRAPHY simplified

    city = Column(String(100))
    state = Column(String(50))

    total_units = Column(Integer)
    sold_units = Column(Integer)
    available_units = Column(Integer)

    project_area_sqft = Column(DECIMAL(15, 2))

    project_start_date = Column(Date)
    expected_completion_date = Column(Date)
    actual_completion_date = Column(Date)

    project_status = Column(String(30))

    starting_price = Column(DECIMAL(15, 2))
    price_range_min = Column(DECIMAL(15, 2))
    price_range_max = Column(DECIMAL(15, 2))

    amenities = Column(ARRAY(Text))
    images = Column(ARRAY(Text))

    brochure_url = Column(Text)
    video_url = Column(Text)

    escrow_account_active = Column(Boolean)
    quarterly_reports_filed = Column(Boolean)

    buyer_complaints_count = Column(Integer)
    violation_count = Column(Integer)

    created_at = Column(TIMESTAMP)
    updated_at = Column(TIMESTAMP)
