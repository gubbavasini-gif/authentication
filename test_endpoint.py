"""Test the document status endpoint directly (ASYNC FIXED)"""

import asyncio
import uuid
import json

from sqlalchemy import select

from app.api.v1.routers.seller_listing import get_document_status
from app.core.database import AsyncSessionLocal
from app.models.users import User


async def test_endpoint():
    async with AsyncSessionLocal() as db:
        try:
            # IDs
            listing_id = uuid.UUID("d73cd93b-65ac-4600-a8b8-17764c57b9cb")
            seller_id = uuid.UUID("913d4a32-791b-47c3-a6c4-a13e89fbfe52")

            # ✅ FIX: Async query (no .query in async)
            result = await db.execute(
                select(User).where(User.id == seller_id)
            )
            user = result.scalars().first()

            if not user:
                print("User not found")
                return

            print("=" * 60)
            print("TESTING DOCUMENT STATUS ENDPOINT")
            print("=" * 60)
            print(f"Listing ID: {listing_id}")
            print(f"Seller: {user.full_name} ({user.email})")

            # ✅ Call endpoint
            result = await get_document_status(listing_id, user, db)

            print("\nRESULT:")
            print("-" * 60)
            print(json.dumps(result, indent=2, default=str))
            print("=" * 60)

        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_endpoint())