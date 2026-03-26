"""Test document status endpoint (ASYNC VERSION)"""

import asyncio
import json
from sqlalchemy import text

from app.core.database import AsyncSessionLocal


async def check_documents():
    async with AsyncSessionLocal() as db:
        try:
            # Find a listing with documents
            result = await db.execute(text(
                "SELECT id, seller_id, property_category, legal_documents FROM property_listings WHERE legal_documents IS NOT NULL LIMIT 1"
            ))
            row = result.fetchone()

            if row:
                listing_id = row[0]
                seller_id = row[1]
                category = row[2]
                legal_docs = row[3]

                print("=" * 60)
                print("LISTING WITH DOCUMENTS FOUND")
                print("=" * 60)
                print(f"Listing ID: {listing_id}")
                print(f"Seller ID: {seller_id}")
                print(f"Category: {category}")

                print("\nLegal Documents JSON:")
                print(json.dumps(legal_docs, indent=2))

                # Check listing_documents table
                docs_result = await db.execute(text(
                    f"SELECT document_type, file_name, uploaded_at FROM listing_documents WHERE listing_id = '{listing_id}'"
                ))
                docs = docs_result.fetchall()

                print(f"\nDocuments in listing_documents table: {len(docs)}")
                for doc in docs:
                    print(f"  - {doc[0]}: {doc[1]} (uploaded: {doc[2]})")

                print("\n" + "=" * 60)
                print("TEST THE ENDPOINT:")
                print("=" * 60)
                print(f"GET /api/v1/seller/land/listings/{listing_id}/documents")
                print(f"Authorization: Bearer <seller_token>")

            else:
                print("No listings with documents found")
                print("\nChecking all listings...")

                all_result = await db.execute(text(
                    "SELECT id, legal_documents FROM property_listings LIMIT 5"
                ))
                listings = all_result.fetchall()

                for listing in listings:
                    print(f"\nListing {listing[0]}: {listing[1]}")

        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(check_documents())