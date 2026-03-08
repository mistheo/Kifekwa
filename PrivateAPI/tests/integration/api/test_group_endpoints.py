"""
Integration tests for group API endpoints.

This module contains integration tests for the group API endpoints,
testing the full HTTP request/response cycle including join workflow.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from beanie import PydanticObjectId
from fastapi import status
from httpx import ASGITransport, AsyncClient

from app.core.context.types import UserContext, UserRole
from app.main import app
from app.models.group import Group
from app.models.group_membership import GroupMembership
from app.models.user import User


@pytest.mark.integration
@pytest.mark.asyncio
class TestJoinGroupEndpoint:
    """Integration tests for POST /api/groups/{group_id}/join endpoint."""

    async def _create_user(
        self, client: AsyncClient, email: str, username: str
    ) -> tuple[str, str, UserContext]:
        """Helper to create and login a user, returns (user_id, token, user_context)."""
        # Register
        register_payload = {
            "email": email,
            "username": username,
            "password": "SecurePass123!",
        }
        register_response = await client.post("/auth/register", json=register_payload)
        assert register_response.status_code == status.HTTP_201_CREATED

        # Login
        login_response = await client.post(
            "/auth/login",
            json={"identifier": email, "password": "SecurePass123!"},
        )
        assert login_response.status_code == status.HTTP_200_OK
        token = login_response.json()["access_token"]
        user = await User.find_by_email(email)
        assert user is not None

        # Create UserContext for patching
        user_context = UserContext(
            id=str(user.id),
            email=user.email,
            role=UserRole(user.role.value),
            username=user.username,
        )

        return str(user.id), token, user_context

    async def _create_group(
        self,
        owner_id: str,
        name: str,
        is_public: bool = True,
        require_approval: bool = False,
        max_members: int | None = None,
    ) -> str:
        """Helper to create a group directly via model."""
        group = Group(
            name=name,
            is_public=is_public,
            require_approval=require_approval,
            max_members=max_members,
            created_by=PydanticObjectId(owner_id),
            owner_id=PydanticObjectId(owner_id),
        )
        await group.insert()
        return str(group.public_id)

    async def test_join_public_group_without_approval_success(self, init_test_db: None) -> None:
        """
        Test joining a public group without require_approval (immediate join).

        Given a public group with require_approval=False
        When POST /api/groups/{id}/join
        Then should return 201 Created
        And membership should have ACTIVE status
        And group member_count should be incremented
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, _, _ = await self._create_user(client, "owner@example.com", "group_owner")
            group_id = await self._create_group(
                owner_id, "Python Developers", is_public=True, require_approval=False
            )
            _, joiner_token, joiner_context = await self._create_user(
                client, "joiner@example.com", "joiner_user"
            )

            # Act
            with patch(
                "app.api.routes.groups.get_current_user_from_context", return_value=joiner_context
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/join",
                    headers={"Authorization": f"Bearer {joiner_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_201_CREATED
            data = response.json()
            assert data["status"] == "active"
            assert data["role"] == "member"
            assert data["message"] == "Successfully joined the group"

            # Verify in database using UUID object
            from uuid import UUID

            group = await Group.find_one(Group.public_id == UUID(group_id))
            assert group is not None
            assert group.member_count == 1

    async def test_join_public_group_with_approval_pending(self, init_test_db: None) -> None:
        """Test joining a group with require_approval=True creates PENDING membership."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, _, _ = await self._create_user(client, "owner@example.com", "group_owner")
            group_id = await self._create_group(
                owner_id, "Exclusive Developers", require_approval=True
            )
            _, joiner_token, joiner_context = await self._create_user(
                client, "joiner@example.com", "joiner_user"
            )

            # Act
            with patch(
                "app.api.routes.groups.get_current_user_from_context", return_value=joiner_context
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/join",
                    headers={"Authorization": f"Bearer {joiner_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_201_CREATED
            data = response.json()
            assert data["status"] == "pending"
            assert data["message"] == "Join request submitted and awaiting approval"

            from uuid import UUID

            group = await Group.find_one(Group.public_id == UUID(group_id))
            assert group.member_count == 0  # Not incremented

    async def test_join_private_group_fails(self, init_test_db: None) -> None:
        """Test that joining a private group returns 403."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, _, _ = await self._create_user(client, "owner@example.com", "group_owner")
            group_id = await self._create_group(owner_id, "Private Team", is_public=False)
            _, joiner_token, joiner_context = await self._create_user(
                client, "joiner@example.com", "joiner_user"
            )

            # Act
            with patch(
                "app.api.routes.groups.get_current_user_from_context", return_value=joiner_context
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/join",
                    headers={"Authorization": f"Bearer {joiner_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_403_FORBIDDEN
            assert "private" in response.json()["detail"].lower()

    async def test_join_group_already_member(self, init_test_db: None) -> None:
        """Test that joining when already a member returns 400."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, _, _ = await self._create_user(client, "owner@example.com", "group_owner")
            group_id = await self._create_group(owner_id, "Python Developers")
            _, joiner_token, joiner_context = await self._create_user(
                client, "joiner@example.com", "joiner_user"
            )

            # Join once
            with patch(
                "app.api.routes.groups.get_current_user_from_context", return_value=joiner_context
            ):
                first_join = await client.post(
                    f"/api/groups/{group_id}/join",
                    headers={"Authorization": f"Bearer {joiner_token}"},
                )
                assert first_join.status_code == status.HTTP_201_CREATED

                # Act - Try to join again
                response = await client.post(
                    f"/api/groups/{group_id}/join",
                    headers={"Authorization": f"Bearer {joiner_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_400_BAD_REQUEST
            assert "already a member" in response.json()["detail"].lower()

    async def test_join_group_already_pending(self, init_test_db: None) -> None:
        """Test that joining when already having pending request returns 400."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, _, _ = await self._create_user(client, "owner@example.com", "group_owner")
            group_id = await self._create_group(owner_id, "Exclusive Group", require_approval=True)
            _, joiner_token, joiner_context = await self._create_user(
                client, "joiner@example.com", "joiner_user"
            )

            # Join once (creates pending)
            with patch(
                "app.api.routes.groups.get_current_user_from_context", return_value=joiner_context
            ):
                first_join = await client.post(
                    f"/api/groups/{group_id}/join",
                    headers={"Authorization": f"Bearer {joiner_token}"},
                )
                assert first_join.status_code == status.HTTP_201_CREATED

                # Act - Try to join again
                response = await client.post(
                    f"/api/groups/{group_id}/join",
                    headers={"Authorization": f"Bearer {joiner_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_400_BAD_REQUEST
            assert "pending" in response.json()["detail"].lower()

    async def test_join_group_at_max_capacity(self, init_test_db: None) -> None:
        """Test that joining a group at max capacity returns 400."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, _, _ = await self._create_user(client, "owner@example.com", "group_owner")
            group_id = await self._create_group(owner_id, "Small Group", max_members=1)
            _, first_token, first_context = await self._create_user(
                client, "first@example.com", "first_user"
            )
            _, second_token, second_context = await self._create_user(
                client, "second@example.com", "second_user"
            )

            # First user joins
            with patch(
                "app.api.routes.groups.get_current_user_from_context", return_value=first_context
            ):
                first_join = await client.post(
                    f"/api/groups/{group_id}/join",
                    headers={"Authorization": f"Bearer {first_token}"},
                )
                assert first_join.status_code == status.HTTP_201_CREATED

            # Act - Second user tries to join
            with patch(
                "app.api.routes.groups.get_current_user_from_context", return_value=second_context
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/join",
                    headers={"Authorization": f"Bearer {second_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_400_BAD_REQUEST
            assert "maximum" in response.json()["detail"].lower()

    async def test_join_group_unauthenticated(self, init_test_db: None) -> None:
        """Test that joining without authentication returns 401."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, _, _ = await self._create_user(client, "owner@example.com", "group_owner")
            group_id = await self._create_group(owner_id, "Public Group")

            # Act - Try to join without patching context (simulates no auth)
            response = await client.post(f"/api/groups/{group_id}/join")

            # Assert
            assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_join_nonexistent_group(self, init_test_db: None) -> None:
        """Test that joining a non-existent group returns 404."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            _, user_token, user_context = await self._create_user(
                client, "user@example.com", "test_user"
            )

            # Act
            fake_group_id = "550e8400-e29b-41d4-a716-446655440000"
            with patch(
                "app.api.routes.groups.get_current_user_from_context", return_value=user_context
            ):
                response = await client.post(
                    f"/api/groups/{fake_group_id}/join",
                    headers={"Authorization": f"Bearer {user_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_404_NOT_FOUND
            assert "not found" in response.json()["detail"].lower()


@pytest.mark.integration
@pytest.mark.asyncio
class TestTransferOwnershipEndpoint:
    """Integration tests for POST /api/groups/{group_id}/transfer endpoint."""

    async def _create_user(
        self, client: AsyncClient, email: str, username: str
    ) -> tuple[str, str, UserContext]:
        """Helper to create and login a user, returns (user_id, token, user_context)."""
        # Register
        register_payload = {
            "email": email,
            "username": username,
            "password": "SecurePass123!",
        }
        register_response = await client.post("/auth/register", json=register_payload)
        assert register_response.status_code == status.HTTP_201_CREATED

        # Login
        login_response = await client.post(
            "/auth/login",
            json={"identifier": email, "password": "SecurePass123!"},
        )
        assert login_response.status_code == status.HTTP_200_OK
        token = login_response.json()["access_token"]
        user = await User.find_by_email(email)
        assert user is not None

        # Create UserContext for patching
        user_context = UserContext(
            id=str(user.id),
            email=user.email,
            role=UserRole(user.role.value),
            username=user.username,
        )

        return str(user.id), token, user_context

    async def _create_group(
        self,
        owner_id: str,
        name: str,
        is_public: bool = True,
        require_approval: bool = False,
        max_members: int | None = None,
    ) -> str:
        """Helper to create a group directly via model."""
        group = Group(
            name=name,
            is_public=is_public,
            require_approval=require_approval,
            max_members=max_members,
            created_by=PydanticObjectId(owner_id),
            owner_id=PydanticObjectId(owner_id),
        )
        await group.insert()
        return str(group.public_id)

    async def _add_member_to_group(
        self, group_id: str, user_id: str, role: str = "member", status: str = "active"
    ) -> None:
        """Helper to add a member to a group directly via model."""
        from uuid import UUID

        from app.models.group_membership import GroupRole, MembershipStatus

        group = await Group.find_one(Group.public_id == UUID(group_id))
        assert group is not None

        membership = GroupMembership(
            user_id=PydanticObjectId(user_id),
            group_id=group.id,
            role=GroupRole(role),
            status=MembershipStatus(status),
            invited_by=None,
            created_by=PydanticObjectId(user_id),
            owner_id=PydanticObjectId(user_id),
        )
        await membership.insert()

    async def test_transfer_ownership_success(self, init_test_db: None) -> None:
        """
        Test successful ownership transfer.

        Given a group owned by user A with member user B (ACTIVE)
        When owner A transfers ownership to user B
        Then should return 200 OK
        And group.owner_id should be updated to user B
        And user B's role should be OWNER
        And user A's role should be demoted to member (or specified role)
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, owner_token, owner_context = await self._create_user(
                client, "owner@example.com", "group_owner"
            )
            member_id, _, member_context = await self._create_user(
                client, "member@example.com", "group_member"
            )
            group_id = await self._create_group(owner_id, "Python Developers")

            # Add member to group
            await self._add_member_to_group(group_id, member_id, role="member", status="active")

            # Act
            transfer_payload = {
                "new_owner_user_id": member_id,
                "new_role_for_previous_owner": "admin",
            }
            with patch(
                "app.api.routes.groups.get_current_user_from_context", return_value=owner_context
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/transfer",
                    json=transfer_payload,
                    headers={"Authorization": f"Bearer {owner_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert data["message"] == "Ownership transferred successfully"
            assert data["group_id"] == group_id
            assert data["previous_owner_id"] == owner_id
            assert data["new_owner_id"] == member_id
            assert data["previous_owner_new_role"] == "admin"

            # Verify in database
            from uuid import UUID

            group = await Group.find_one(Group.public_id == UUID(group_id))
            assert group is not None
            assert str(group.owner_id) == member_id

            # Verify memberships
            new_owner_membership = await GroupMembership.find_one(
                GroupMembership.group_id == group.id,
                GroupMembership.user_id == PydanticObjectId(member_id),
            )
            assert new_owner_membership is not None
            assert new_owner_membership.role.value == "owner"

            previous_owner_membership = await GroupMembership.find_one(
                GroupMembership.group_id == group.id,
                GroupMembership.user_id == PydanticObjectId(owner_id),
            )
            assert previous_owner_membership is not None
            assert previous_owner_membership.role.value == "admin"

    async def test_transfer_ownership_non_owner_fails(self, init_test_db: None) -> None:
        """Test that non-owners cannot transfer ownership."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, _, _ = await self._create_user(client, "owner@example.com", "group_owner")
            member_id, member_token, member_context = await self._create_user(
                client, "member@example.com", "group_member"
            )
            other_id, _, _ = await self._create_user(client, "other@example.com", "other_user")
            group_id = await self._create_group(owner_id, "Python Developers")

            # Add members to group
            await self._add_member_to_group(group_id, member_id, role="member", status="active")
            await self._add_member_to_group(group_id, other_id, role="member", status="active")

            # Act - Member tries to transfer
            transfer_payload = {
                "new_owner_user_id": other_id,
                "new_role_for_previous_owner": "member",
            }
            with patch(
                "app.api.routes.groups.get_current_user_from_context", return_value=member_context
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/transfer",
                    json=transfer_payload,
                    headers={"Authorization": f"Bearer {member_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_403_FORBIDDEN
            assert "only the group owner" in response.json()["detail"].lower()

    async def test_transfer_ownership_to_self_fails(self, init_test_db: None) -> None:
        """Test that transferring to self fails."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, owner_token, owner_context = await self._create_user(
                client, "owner@example.com", "group_owner"
            )
            group_id = await self._create_group(owner_id, "Python Developers")

            # Act
            transfer_payload = {
                "new_owner_user_id": owner_id,
                "new_role_for_previous_owner": "admin",
            }
            with patch(
                "app.api.routes.groups.get_current_user_from_context", return_value=owner_context
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/transfer",
                    json=transfer_payload,
                    headers={"Authorization": f"Bearer {owner_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_400_BAD_REQUEST
            assert "cannot transfer ownership to yourself" in response.json()["detail"].lower()

    async def test_transfer_ownership_to_non_member_fails(self, init_test_db: None) -> None:
        """Test that transferring to non-member fails."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, owner_token, owner_context = await self._create_user(
                client, "owner@example.com", "group_owner"
            )
            non_member_id, _, _ = await self._create_user(
                client, "nonmember@example.com", "non_member"
            )
            group_id = await self._create_group(owner_id, "Python Developers")

            # Act
            transfer_payload = {
                "new_owner_user_id": non_member_id,
                "new_role_for_previous_owner": "admin",
            }
            with patch(
                "app.api.routes.groups.get_current_user_from_context", return_value=owner_context
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/transfer",
                    json=transfer_payload,
                    headers={"Authorization": f"Bearer {owner_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_400_BAD_REQUEST
            assert "must be an existing member" in response.json()["detail"].lower()

    async def test_transfer_ownership_to_pending_member_fails(self, init_test_db: None) -> None:
        """Test that transferring to pending member fails."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, owner_token, owner_context = await self._create_user(
                client, "owner@example.com", "group_owner"
            )
            pending_member_id, _, _ = await self._create_user(
                client, "pending@example.com", "pending_member"
            )
            group_id = await self._create_group(owner_id, "Python Developers")

            # Add pending member to group
            await self._add_member_to_group(
                group_id, pending_member_id, role="member", status="pending"
            )

            # Act
            transfer_payload = {
                "new_owner_user_id": pending_member_id,
                "new_role_for_previous_owner": "admin",
            }
            with patch(
                "app.api.routes.groups.get_current_user_from_context", return_value=owner_context
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/transfer",
                    json=transfer_payload,
                    headers={"Authorization": f"Bearer {owner_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_400_BAD_REQUEST
            assert "must be active" in response.json()["detail"].lower()

    async def test_transfer_ownership_nonexistent_group(self, init_test_db: None) -> None:
        """Test that transferring ownership of non-existent group returns 404."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, owner_token, owner_context = await self._create_user(
                client, "owner@example.com", "group_owner"
            )
            member_id, _, _ = await self._create_user(client, "member@example.com", "member_user")

            # Act
            fake_group_id = "550e8400-e29b-41d4-a716-446655440000"
            transfer_payload = {
                "new_owner_user_id": member_id,
                "new_role_for_previous_owner": "admin",
            }
            with patch(
                "app.api.routes.groups.get_current_user_from_context", return_value=owner_context
            ):
                response = await client.post(
                    f"/api/groups/{fake_group_id}/transfer",
                    json=transfer_payload,
                    headers={"Authorization": f"Bearer {owner_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_404_NOT_FOUND
            assert "not found" in response.json()["detail"].lower()

    async def test_transfer_ownership_nonexistent_user(self, init_test_db: None) -> None:
        """Test that transferring to non-existent user returns 404."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, owner_token, owner_context = await self._create_user(
                client, "owner@example.com", "group_owner"
            )
            group_id = await self._create_group(owner_id, "Python Developers")

            # Act
            fake_user_id = "507f1f77bcf86cd799439011"  # Valid ObjectId format but doesn't exist
            transfer_payload = {
                "new_owner_user_id": fake_user_id,
                "new_role_for_previous_owner": "admin",
            }
            with patch(
                "app.api.routes.groups.get_current_user_from_context", return_value=owner_context
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/transfer",
                    json=transfer_payload,
                    headers={"Authorization": f"Bearer {owner_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_404_NOT_FOUND
            assert "user" in response.json()["detail"].lower()
            assert "not found" in response.json()["detail"].lower()

    async def test_transfer_ownership_unauthenticated(self, init_test_db: None) -> None:
        """Test that transferring without authentication returns 401."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, _, _ = await self._create_user(client, "owner@example.com", "group_owner")
            member_id, _, _ = await self._create_user(client, "member@example.com", "member_user")
            group_id = await self._create_group(owner_id, "Python Developers")

            # Act - Try to transfer without patching context (simulates no auth)
            transfer_payload = {
                "new_owner_user_id": member_id,
                "new_role_for_previous_owner": "admin",
            }
            response = await client.post(f"/api/groups/{group_id}/transfer", json=transfer_payload)

            # Assert
            assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_transfer_ownership_invalid_role(self, init_test_db: None) -> None:
        """
        Test that transferring with invalid role
        for previous owner fails with Pydantic validation.
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, owner_token, owner_context = await self._create_user(
                client, "owner@example.com", "group_owner"
            )
            member_id, _, _ = await self._create_user(client, "member@example.com", "member_user")
            group_id = await self._create_group(owner_id, "Python Developers")

            # Add member to group
            await self._add_member_to_group(group_id, member_id, role="member", status="active")

            # Act - Use invalid role
            transfer_payload = {
                "new_owner_user_id": member_id,
                "new_role_for_previous_owner": "invalid_role",
            }
            with patch(
                "app.api.routes.groups.get_current_user_from_context", return_value=owner_context
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/transfer",
                    json=transfer_payload,
                    headers={"Authorization": f"Bearer {owner_token}"},
                )

            # Assert - Pydantic validation returns 422 for schema validation errors
            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_transfer_ownership_previous_owner_to_owner_fails(
        self, init_test_db: None
    ) -> None:
        """Test that setting previous owner role to OWNER fails with Pydantic validation."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, owner_token, owner_context = await self._create_user(
                client, "owner@example.com", "group_owner"
            )
            member_id, _, _ = await self._create_user(client, "member@example.com", "member_user")
            group_id = await self._create_group(owner_id, "Python Developers")

            # Add member to group
            await self._add_member_to_group(group_id, member_id, role="member", status="active")

            # Act - Try to set previous owner role to owner
            transfer_payload = {
                "new_owner_user_id": member_id,
                "new_role_for_previous_owner": "owner",
            }
            with patch(
                "app.api.routes.groups.get_current_user_from_context", return_value=owner_context
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/transfer",
                    json=transfer_payload,
                    headers={"Authorization": f"Bearer {owner_token}"},
                )

            # Assert - Pydantic validation returns 422 (pattern mismatch: must be admin or member)
            assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.integration
@pytest.mark.asyncio
class TestInvitationWorkflowEndpoints:
    """Integration tests for group invitation workflow endpoints."""

    def _mock_redis(self) -> MagicMock:
        """Create a mock Redis client for tests."""
        mock_client = MagicMock()
        mock_client.get = AsyncMock(return_value=None)
        mock_client.set = AsyncMock(return_value=True)
        mock_client.setex = AsyncMock(return_value=True)
        mock_client.delete = AsyncMock(return_value=True)
        mock_client.exists = AsyncMock(return_value=False)
        mock_client.ttl = AsyncMock(return_value=-1)
        return mock_client

    async def _create_user(
        self, client: AsyncClient, email: str, username: str
    ) -> tuple[str, str, UserContext]:
        """Helper to create and login a user, returns (user_id, token, user_context)."""
        # Register
        register_payload = {
            "email": email,
            "username": username,
            "password": "SecurePass123!",
        }
        register_response = await client.post("/auth/register", json=register_payload)
        assert register_response.status_code == status.HTTP_201_CREATED

        # Login
        login_response = await client.post(
            "/auth/login",
            json={"identifier": email, "password": "SecurePass123!"},
        )
        assert login_response.status_code == status.HTTP_200_OK
        token = login_response.json()["access_token"]
        user = await User.find_by_email(email)
        assert user is not None

        # Create UserContext for patching
        user_context = UserContext(
            id=str(user.id),
            email=user.email,
            role=UserRole(user.role.value),
            username=user.username,
        )

        return str(user.id), token, user_context

    async def _create_group(
        self,
        owner_id: str,
        name: str,
        is_public: bool = True,
        require_approval: bool = False,
        max_members: int | None = None,
    ) -> str:
        """Helper to create a group directly via model."""
        group = Group(
            name=name,
            is_public=is_public,
            require_approval=require_approval,
            max_members=max_members,
            created_by=PydanticObjectId(owner_id),
            owner_id=PydanticObjectId(owner_id),
        )
        await group.insert()
        return str(group.public_id)

    async def _add_member_to_group(
        self, group_id: str, user_id: str, role: str = "member", status: str = "active"
    ) -> None:
        """Helper to add a member to a group directly via model."""
        from uuid import UUID

        from app.models.group_membership import GroupRole, MembershipStatus

        group = await Group.find_one(Group.public_id == UUID(group_id))
        assert group is not None

        membership = GroupMembership(
            user_id=PydanticObjectId(user_id),
            group_id=group.id,
            role=GroupRole(role),
            status=MembershipStatus(status),
            invited_by=None,
            created_by=PydanticObjectId(user_id),
            owner_id=PydanticObjectId(user_id),
        )
        await membership.insert()

    async def test_invite_member_success(self, init_test_db: None) -> None:
        """
        Test successful member invitation by group owner.

        Given a group owner
        When owner invites a user to the group
        Then should return 201 Created
        And membership should be created with PENDING status
        And invitation token should be generated
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, owner_token, owner_context = await self._create_user(
                client, "owner@example.com", "group_owner"
            )
            invitee_id, _, _ = await self._create_user(
                client, "invitee@example.com", "invitee_user"
            )
            group_id = await self._create_group(
                owner_id, "Python Developers", require_approval=True
            )

            # Act
            mock_redis = self._mock_redis()
            with (
                patch(
                    "app.api.routes.groups.get_current_user_from_context",
                    return_value=owner_context,
                ),
                patch("app.api.routes.groups.get_redis", return_value=mock_redis),
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/members",
                    params={"user_id": invitee_id, "role": "member"},
                    headers={"Authorization": f"Bearer {owner_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_201_CREATED
            data = response.json()
            assert data["status"] == "pending"
            assert data["user_id"] == invitee_id
            assert data["invited_by"] == owner_id
            assert data["message"] == "Member invited successfully"
            assert "invitation_token" in data  # Token should be present for PENDING invitations

    async def test_invite_member_non_admin_fails(self, init_test_db: None) -> None:
        """Test that non-admin members cannot invite others."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, _, _ = await self._create_user(client, "owner@example.com", "group_owner")
            member_id, member_token, member_context = await self._create_user(
                client, "member@example.com", "group_member"
            )
            invitee_id, _, _ = await self._create_user(
                client, "invitee@example.com", "invitee_user"
            )
            group_id = await self._create_group(owner_id, "Python Developers")

            # Add member to group (without invite permission)
            await self._add_member_to_group(group_id, member_id, role="member", status="active")

            # Act - Member tries to invite
            with patch(
                "app.api.routes.groups.get_current_user_from_context", return_value=member_context
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/members",
                    params={"user_id": invitee_id, "role": "member"},
                    headers={"Authorization": f"Bearer {member_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_403_FORBIDDEN
            assert "permission" in response.json()["detail"].lower()

    async def test_invite_member_already_member_fails(self, init_test_db: None) -> None:
        """Test that inviting an existing member fails."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, owner_token, owner_context = await self._create_user(
                client, "owner@example.com", "group_owner"
            )
            member_id, _, _ = await self._create_user(client, "member@example.com", "member_user")
            group_id = await self._create_group(owner_id, "Python Developers")

            # Add member to group first
            await self._add_member_to_group(group_id, member_id, role="member", status="active")

            # Act - Try to invite same user again
            with patch(
                "app.api.routes.groups.get_current_user_from_context", return_value=owner_context
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/members",
                    params={"user_id": member_id, "role": "member"},
                    headers={"Authorization": f"Bearer {owner_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_400_BAD_REQUEST
            assert "already a member" in response.json()["detail"].lower()

    async def test_invite_member_unauthenticated(self, init_test_db: None) -> None:
        """Test that inviting without authentication fails."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, _, _ = await self._create_user(client, "owner@example.com", "group_owner")
            invitee_id, _, _ = await self._create_user(
                client, "invitee@example.com", "invitee_user"
            )
            group_id = await self._create_group(owner_id, "Python Developers")

            # Act - Try to invite without auth
            response = await client.post(
                f"/api/groups/{group_id}/members",
                params={"user_id": invitee_id, "role": "member"},
            )

            # Assert
            assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_accept_invitation_success(self, init_test_db: None) -> None:
        """
        Test successful invitation acceptance.

        Given a pending invitation
        When invited user accepts with valid token
        Then should return 200 OK
        And membership status should change to ACTIVE
        And group member_count should be incremented
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, owner_token, owner_context = await self._create_user(
                client, "owner@example.com", "group_owner"
            )
            invitee_id, invitee_token, invitee_context = await self._create_user(
                client, "invitee@example.com", "invitee_user"
            )
            group_id = await self._create_group(
                owner_id, "Python Developers", require_approval=True
            )

            # Owner invites user
            mock_redis = self._mock_redis()
            with (
                patch(
                    "app.api.routes.groups.get_current_user_from_context",
                    return_value=owner_context,
                ),
                patch("app.api.routes.groups.get_redis", return_value=mock_redis),
            ):
                invite_response = await client.post(
                    f"/api/groups/{group_id}/members",
                    params={"user_id": invitee_id, "role": "member"},
                    headers={"Authorization": f"Bearer {owner_token}"},
                )
            assert invite_response.status_code == status.HTTP_201_CREATED
            invitation_data = invite_response.json()
            membership_id = invitation_data["id"]
            invitation_token = invitation_data.get("invitation_token")
            assert invitation_token is not None

            # Act - Invitee accepts invitation
            with (
                patch(
                    "app.api.routes.groups.get_current_user_from_context",
                    return_value=invitee_context,
                ),
                patch("app.api.routes.groups.get_redis", return_value=mock_redis),
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/members/{membership_id}/accept",
                    params={"token": invitation_token},
                    headers={"Authorization": f"Bearer {invitee_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_200_OK
            data = response.json()
            assert data["status"] == "active"
            assert data["message"] == "Invitation accepted successfully"

            # Verify group member count updated
            from uuid import UUID

            group = await Group.find_one(Group.public_id == UUID(group_id))
            assert group is not None
            assert group.member_count == 1

    async def test_accept_invitation_wrong_user_fails(self, init_test_db: None) -> None:
        """Test that non-invited user cannot accept someone else's invitation."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, owner_token, owner_context = await self._create_user(
                client, "owner@example.com", "group_owner"
            )
            invitee_id, _, _ = await self._create_user(
                client, "invitee@example.com", "invitee_user"
            )
            other_id, other_token, other_context = await self._create_user(
                client, "other@example.com", "other_user"
            )
            group_id = await self._create_group(
                owner_id, "Python Developers", require_approval=True
            )

            # Owner invites user
            mock_redis = self._mock_redis()
            with (
                patch(
                    "app.api.routes.groups.get_current_user_from_context",
                    return_value=owner_context,
                ),
                patch("app.api.routes.groups.get_redis", return_value=mock_redis),
            ):
                invite_response = await client.post(
                    f"/api/groups/{group_id}/members",
                    params={"user_id": invitee_id, "role": "member"},
                    headers={"Authorization": f"Bearer {owner_token}"},
                )
            assert invite_response.status_code == status.HTTP_201_CREATED
            invitation_data = invite_response.json()
            membership_id = invitation_data["id"]
            invitation_token = invitation_data.get("invitation_token")

            # Act - Different user tries to accept
            with (
                patch(
                    "app.api.routes.groups.get_current_user_from_context",
                    return_value=other_context,
                ),
                patch("app.api.routes.groups.get_redis", return_value=mock_redis),
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/members/{membership_id}/accept",
                    params={"token": invitation_token},
                    headers={"Authorization": f"Bearer {other_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_403_FORBIDDEN
            assert "only accept your own" in response.json()["detail"].lower()

    async def test_accept_invitation_invalid_token_fails(self, init_test_db: None) -> None:
        """Test that accepting with invalid token fails."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, owner_token, owner_context = await self._create_user(
                client, "owner@example.com", "group_owner"
            )
            invitee_id, invitee_token, invitee_context = await self._create_user(
                client, "invitee@example.com", "invitee_user"
            )
            group_id = await self._create_group(
                owner_id, "Python Developers", require_approval=True
            )

            # Owner invites user
            mock_redis = self._mock_redis()
            with (
                patch(
                    "app.api.routes.groups.get_current_user_from_context",
                    return_value=owner_context,
                ),
                patch("app.api.routes.groups.get_redis", return_value=mock_redis),
            ):
                invite_response = await client.post(
                    f"/api/groups/{group_id}/members",
                    params={"user_id": invitee_id, "role": "member"},
                    headers={"Authorization": f"Bearer {owner_token}"},
                )
            assert invite_response.status_code == status.HTTP_201_CREATED
            membership_id = invite_response.json()["id"]

            # Act - Accept with invalid token
            with (
                patch(
                    "app.api.routes.groups.get_current_user_from_context",
                    return_value=invitee_context,
                ),
                patch("app.api.routes.groups.get_redis", return_value=mock_redis),
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/members/{membership_id}/accept",
                    params={"token": "invalid_token_xyz"},
                    headers={"Authorization": f"Bearer {invitee_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_401_UNAUTHORIZED
            assert "invalid" in response.json()["detail"].lower()

    async def test_reject_invitation_success(self, init_test_db: None) -> None:
        """
        Test successful invitation rejection.

        Given a pending invitation
        When invited user rejects it
        Then should return 204 No Content
        And membership should be soft-deleted
        """
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, owner_token, owner_context = await self._create_user(
                client, "owner@example.com", "group_owner"
            )
            invitee_id, invitee_token, invitee_context = await self._create_user(
                client, "invitee@example.com", "invitee_user"
            )
            group_id = await self._create_group(
                owner_id, "Python Developers", require_approval=True
            )

            # Owner invites user
            mock_redis = self._mock_redis()
            with (
                patch(
                    "app.api.routes.groups.get_current_user_from_context",
                    return_value=owner_context,
                ),
                patch("app.api.routes.groups.get_redis", return_value=mock_redis),
            ):
                invite_response = await client.post(
                    f"/api/groups/{group_id}/members",
                    params={"user_id": invitee_id, "role": "member"},
                    headers={"Authorization": f"Bearer {owner_token}"},
                )
            assert invite_response.status_code == status.HTTP_201_CREATED
            membership_id = invite_response.json()["id"]

            # Act - Invitee rejects invitation
            with (
                patch(
                    "app.api.routes.groups.get_current_user_from_context",
                    return_value=invitee_context,
                ),
                patch("app.api.routes.groups.get_redis", return_value=mock_redis),
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/members/{membership_id}/reject",
                    headers={"Authorization": f"Bearer {invitee_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_204_NO_CONTENT

            # Verify membership was soft-deleted
            from uuid import UUID

            membership = await GroupMembership.find_one(
                GroupMembership.public_id == UUID(membership_id)
            )
            assert membership is None or membership.is_active is False

    async def test_reject_invitation_wrong_user_fails(self, init_test_db: None) -> None:
        """Test that non-invited user cannot reject someone else's invitation."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, owner_token, owner_context = await self._create_user(
                client, "owner@example.com", "group_owner"
            )
            invitee_id, _, _ = await self._create_user(
                client, "invitee@example.com", "invitee_user"
            )
            other_id, other_token, other_context = await self._create_user(
                client, "other@example.com", "other_user"
            )
            group_id = await self._create_group(
                owner_id, "Python Developers", require_approval=True
            )

            # Owner invites user
            mock_redis = self._mock_redis()
            with (
                patch(
                    "app.api.routes.groups.get_current_user_from_context",
                    return_value=owner_context,
                ),
                patch("app.api.routes.groups.get_redis", return_value=mock_redis),
            ):
                invite_response = await client.post(
                    f"/api/groups/{group_id}/members",
                    params={"user_id": invitee_id, "role": "member"},
                    headers={"Authorization": f"Bearer {owner_token}"},
                )
            assert invite_response.status_code == status.HTTP_201_CREATED
            membership_id = invite_response.json()["id"]

            # Act - Different user tries to reject
            with (
                patch(
                    "app.api.routes.groups.get_current_user_from_context",
                    return_value=other_context,
                ),
                patch("app.api.routes.groups.get_redis", return_value=mock_redis),
            ):
                response = await client.post(
                    f"/api/groups/{group_id}/members/{membership_id}/reject",
                    headers={"Authorization": f"Bearer {other_token}"},
                )

            # Assert
            assert response.status_code == status.HTTP_403_FORBIDDEN
            assert "only reject your own" in response.json()["detail"].lower()

    async def test_reject_invitation_unauthenticated(self, init_test_db: None) -> None:
        """Test that rejecting without authentication fails."""
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Arrange
            owner_id, owner_token, owner_context = await self._create_user(
                client, "owner@example.com", "group_owner"
            )
            invitee_id, _, _ = await self._create_user(
                client, "invitee@example.com", "invitee_user"
            )
            group_id = await self._create_group(
                owner_id, "Python Developers", require_approval=True
            )

            # Owner invites user
            mock_redis = self._mock_redis()
            with (
                patch(
                    "app.api.routes.groups.get_current_user_from_context",
                    return_value=owner_context,
                ),
                patch("app.api.routes.groups.get_redis", return_value=mock_redis),
            ):
                invite_response = await client.post(
                    f"/api/groups/{group_id}/members",
                    params={"user_id": invitee_id, "role": "member"},
                    headers={"Authorization": f"Bearer {owner_token}"},
                )
            assert invite_response.status_code == status.HTTP_201_CREATED
            membership_id = invite_response.json()["id"]

            # Act - Try to reject without auth
            response = await client.post(
                f"/api/groups/{group_id}/members/{membership_id}/reject",
            )

            # Assert
            assert response.status_code == status.HTTP_401_UNAUTHORIZED
