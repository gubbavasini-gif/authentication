
# create_admin.py

import sys
import asyncio

sys.path.append(".")

from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.models.users import User, AccountStatus, UserType
from app.utils.security import PasswordHasher


async def create_admin_user():

    async with AsyncSessionLocal() as db:

        try:
            # Check if admin already exists
            result = await db.execute(
                select(User).where(User.email == "admin@realestate.com")
            )

            existing_admin = result.scalars().first()

            if existing_admin:
                print("Admin user already exists!")
                print(f"Email: {existing_admin.email}")
                print(f"User Type: {existing_admin.user_type}")
                return

            # Create admin user
            admin = User(
                email="admin@realestate.com",
                phone="+911234567890",
                password_hash=PasswordHasher.get_password_hash("Admin@12345"),
                user_type=UserType.ADMIN.value,
                full_name="System Administrator",
                account_status=AccountStatus.ACTIVE.value,
                is_active=True,
                is_email_verified=True,
                is_phone_verified=True,
            )

            db.add(admin)

            await db.commit()

            print("✅ Admin user created successfully!")
            print("Email: admin@realestate.com")
            print("Password: Admin@12345")
            print(f"User Type: {admin.user_type}")

            # Verify creation
            result = await db.execute(
                select(User).where(User.email == "admin@realestate.com")
            )

            created_admin = result.scalars().first()

            print("\n✅ Verification:")
            print(f"ID: {created_admin.id}")
            print(f"Email: {created_admin.email}")
            print(f"User Type: {created_admin.user_type}")
            print(f"Email Verified: {created_admin.is_email_verified}")
            print(f"Phone Verified: {created_admin.is_phone_verified}")
            print(f"Account Status: {created_admin.account_status}")

        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()

            await db.rollback()


if __name__ == "__main__":
    asyncio.run(create_admin_user())

