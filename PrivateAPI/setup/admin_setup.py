"""Setup script for creating default super admin user."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from beanie import PydanticObjectId

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.config.database import DatabaseManager
from app.config.settings import get_settings
from app.models.user import User, UserRole
from app.core.security import hash_password


async def create_default_super_admin() -> None:
    """
    Create default super admin user if it doesn't exist.

    Default credentials:
    - Username: iamsuperadmin
    - Password: default1234@superadmin
    - Email: superadmin@kifekwa.local
    - Role: SUPER_ADMIN
    """
    settings = get_settings()

    # Import document models
    from app.models.base import BaseFastForgeDocument
    from app.models.group import Group
    from app.models.group_membership import GroupMembership

    # Initialize database with document models
    db_manager = DatabaseManager()
    document_models = [BaseFastForgeDocument, User, Group, GroupMembership]
    await db_manager.connect(document_models=document_models)

    try:
        # Check if super admin already exists
        existing_admin = await User.find_by_username("iamsuperadmin")

        if existing_admin:
            print("Super admin user 'iamsuperadmin' already exists")
            return

        # Create super admin user
        super_admin = User(
            username="iamsuperadmin",
            email="superadmin@example.com",
            hashed_password=hash_password("default1234@superadmin"),
            role=UserRole.SUPER_ADMIN,
            email_verified=True,
            is_active=True,
            first_name="Super",
            last_name="Admin",
            created_by=PydanticObjectId(),
        )

        # Save user
        await super_admin.insert()

        print("  Super admin user created successfully")
        print("  Username: iamsuperadmin")
        print("  Password: default1234@superadmin")
        print("  Email: superadmin@example.com")
        print("  Role: SUPER_ADMIN")
        print("\n IMPORTANT: Change the default password in production!")

    except Exception as e:
        print(f"✗ Error creating super admin: {e}")
        raise

    finally:
        # Close database connection
        await db_manager.disconnect()


async def main() -> None:
    """Main entry point for admin setup."""
    print("=" * 60)
    print("kifekwa Admin Setup")
    print("=" * 60)
    print()

    await create_default_super_admin()

    print()
    print("=" * 60)
    print("Setup completed!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
