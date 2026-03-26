
# seed_properties.py
import sys
import os
import logging
import asyncio
from datetime import datetime
from sqlalchemy import select, func

# Add project path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import AsyncSessionLocal
from app.models.listing import PropertyListing, ListingStatus, VerificationStatus
from app.models.users import User, AccountStatus
from app.utils.security import PasswordHasher

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)


async def seed_properties():

    async with AsyncSessionLocal() as db:

        try:
            logger.info("=" * 60)
            logger.info("🏠 PROPERTY DATABASE SEEDER")
            logger.info("=" * 60)

            SELLER_EMAIL = "seller@realestate.com"

            # -------- FIND SELLER --------
            result = await db.execute(
                select(User).where(User.email == SELLER_EMAIL)
            )
            seller = result.scalar_one_or_none()

            if not seller:
                logger.info("👤 Creating seller...")

                seller = User(
                    email=SELLER_EMAIL,
                    phone="+919876543210",
                    password_hash=PasswordHasher.get_password_hash("Seller@123"),
                    user_type="seller",
                    full_name="Property Seller",
                    account_status=AccountStatus.ACTIVE.value,
                    is_active=True,
                    is_email_verified=True,
                    is_phone_verified=True,
                    email_verified_at=datetime.utcnow(),
                    phone_verified_at=datetime.utcnow()
                )

                db.add(seller)
                await db.flush()

                logger.info("✅ Seller created")

            else:
                logger.info(f"✅ Using existing seller: {seller.full_name}")

            seller_id = seller.id

            # -------- PROPERTY DATA --------
            properties = [
                {
                    "survey_number": "403",
                    "sub_survey_number": "2",
                    "village": "Kondapur",
                    "mandal": "Serilingampally",
                    "district": "Hyderabad",
                    "state": "Telangana",
                    "pincode": "500084",
                    "property_category": "agricultural",
                    "total_area_sqft": 2400,
                    "total_area_acres": 0.055,
                    "expected_price": 5000000,
                    "soil_type": "black",
                    "water_availability": "borewell",
                    "road_access": True,
                    "road_width": 20,
                    "is_corner_plot": False,
                    "amenities": ["electricity", "borewell"],
                    "status": ListingStatus.APPROVED.value,
                    "verification_status": VerificationStatus.VERIFIED.value,
                    "seller_id": seller_id,
                    "published_at": datetime.utcnow()
                }
            ]

            # -------- INSERT PROPERTIES --------
            count = 0

            for data in properties:

                result = await db.execute(
                    select(PropertyListing).where(
                        PropertyListing.survey_number == data["survey_number"],
                        PropertyListing.village == data["village"]
                    )
                )

                existing = result.scalar_one_or_none()

                if not existing:

                    if "address" not in data:
                        data["address"] = f"Survey No. {data['survey_number']}, {data['village']}"

                    property_obj = PropertyListing(**data)
                    db.add(property_obj)

                    count += 1
                    logger.info(f"✓ Added {data['survey_number']} - {data['village']}")

                else:
                    logger.info(f"○ Exists {data['survey_number']}")

            await db.commit()

            # -------- SUMMARY --------
            result = await db.execute(
                select(func.count(PropertyListing.id))
            )

            total = result.scalar()

            logger.info(f"\n✅ Seeded {count} new properties")
            logger.info(f"📊 Total properties: {total}")

        except Exception as e:

            await db.rollback()

            logger.error(f"❌ Error seeding data: {e}")
            import traceback
            traceback.print_exc()

        logger.info("=" * 60)


if __name__ == "__main__":
    asyncio.run(seed_properties())