"""
Comprehensive tests for AuthLevel support in @crud_model decorator.

Tests validation, storage, and retrieval of authentication levels
per operation in the CRUD model decorator.
"""

from __future__ import annotations

import pytest

from app.core.decorators.model import crud_model
from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import EndpointConfig, ModelRegistry


class MockDocument:
    """Mock base document class for testing."""


@pytest.fixture
def registry() -> ModelRegistry:
    """Create a fresh ModelRegistry instance for each test."""
    from app.utils.singleton import SingletonMeta

    SingletonMeta.clear_instance(ModelRegistry)
    return ModelRegistry()


@pytest.mark.unit
class TestAuthLevelEnum:
    """Tests for AuthLevel enum itself."""

    def test_auth_level_values(self) -> None:
        """Test that all AuthLevel values are correct."""
        assert AuthLevel.PUBLIC.value == "public"
        assert AuthLevel.AUTHENTICATED.value == "authenticated"
        assert AuthLevel.OWNER.value == "owner"
        assert AuthLevel.ADMIN.value == "admin"
        assert AuthLevel.CUSTOM.value == "custom"

    def test_auth_level_string_representation(self) -> None:
        """Test string representation of AuthLevel."""
        assert str(AuthLevel.PUBLIC) == "public"
        assert str(AuthLevel.AUTHENTICATED) == "authenticated"

    def test_auth_level_repr(self) -> None:
        """Test repr of AuthLevel."""
        assert repr(AuthLevel.PUBLIC) == "<AuthLevel.PUBLIC: 'public'>"
        assert repr(AuthLevel.ADMIN) == "<AuthLevel.ADMIN: 'admin'>"

    def test_auth_level_comparison(self) -> None:
        """Test AuthLevel equality comparison."""
        assert AuthLevel.PUBLIC == AuthLevel.PUBLIC
        assert AuthLevel.ADMIN != AuthLevel.PUBLIC  # type: ignore[comparison-overlap]
        assert AuthLevel.AUTHENTICATED == AuthLevel.AUTHENTICATED

    def test_all_auth_levels_exist(self) -> None:
        """Test that all expected auth levels exist."""
        expected_levels = {"PUBLIC", "AUTHENTICATED", "OWNER", "ADMIN", "CUSTOM"}
        actual_levels = {level.name for level in AuthLevel}
        assert actual_levels == expected_levels


@pytest.mark.unit
class TestAuthLevelValidation:
    """Tests for auth level validation in @crud_model."""

    def test_valid_single_auth_level(self, registry: ModelRegistry) -> None:
        """Test that valid single auth level is accepted."""
        for auth_level in AuthLevel:

            @crud_model(table_name=f"test_{auth_level.value}", auth=auth_level)
            class TestModel(MockDocument):
                """Test model."""

            config = registry.get_model_config("TestModel")
            assert config is not None

            # All operations should have the same auth level
            for operation in CRUDOperation:
                assert config.get_auth_level(operation) == auth_level

            # Clear for next iteration
            from app.utils.singleton import SingletonMeta

            SingletonMeta.clear_instance(ModelRegistry)
            registry = ModelRegistry()

    def test_valid_per_operation_auth_levels(self, registry: ModelRegistry) -> None:
        """Test that valid per-operation auth levels are accepted."""

        @crud_model(
            table_name="test_model",
            auth={
                CRUDOperation.CREATE: AuthLevel.PUBLIC,
                CRUDOperation.READ: AuthLevel.AUTHENTICATED,
                CRUDOperation.UPDATE: AuthLevel.OWNER,
                CRUDOperation.DELETE: AuthLevel.ADMIN,
                CRUDOperation.LIST: AuthLevel.CUSTOM,
            },
        )
        class TestModel(MockDocument):
            """Test model."""

        config = registry.get_model_config("TestModel")
        assert config is not None
        assert config.get_auth_level(CRUDOperation.CREATE) == AuthLevel.PUBLIC
        assert config.get_auth_level(CRUDOperation.READ) == AuthLevel.AUTHENTICATED
        assert config.get_auth_level(CRUDOperation.UPDATE) == AuthLevel.OWNER
        assert config.get_auth_level(CRUDOperation.DELETE) == AuthLevel.ADMIN
        assert config.get_auth_level(CRUDOperation.LIST) == AuthLevel.CUSTOM

    def test_mixed_auth_configuration(self, registry: ModelRegistry) -> None:
        """Test mixing specific and default auth levels."""

        @crud_model(
            table_name="mixed_auth",
            auth={
                CRUDOperation.CREATE: AuthLevel.PUBLIC,
                CRUDOperation.DELETE: AuthLevel.ADMIN,
                # Other operations should use default AUTHENTICATED
            },
        )
        class MixedAuth(MockDocument):
            """Mixed auth model."""

        config = registry.get_model_config("MixedAuth")
        assert config is not None

        # Explicitly configured
        assert config.get_auth_level(CRUDOperation.CREATE) == AuthLevel.PUBLIC
        assert config.get_auth_level(CRUDOperation.DELETE) == AuthLevel.ADMIN

        # Should use default AUTHENTICATED
        assert config.get_auth_level(CRUDOperation.READ) == AuthLevel.AUTHENTICATED
        assert config.get_auth_level(CRUDOperation.UPDATE) == AuthLevel.AUTHENTICATED
        assert config.get_auth_level(CRUDOperation.LIST) == AuthLevel.AUTHENTICATED


@pytest.mark.unit
class TestAuthLevelStorage:
    """Tests for auth level storage and retrieval."""

    def test_auth_level_stored_in_endpoint_config(self, registry: ModelRegistry) -> None:
        """Test that auth levels are stored in EndpointConfig."""

        @crud_model(
            table_name="storage_test",
            auth={
                CRUDOperation.CREATE: AuthLevel.PUBLIC,
                CRUDOperation.READ: AuthLevel.OWNER,
            },
        )
        class StorageTest(MockDocument):
            """Storage test model."""

        config = registry.get_model_config("StorageTest")
        assert config is not None

        # Get endpoint config and verify auth level is stored
        create_endpoint = config.get_endpoint_config(CRUDOperation.CREATE)
        assert create_endpoint is not None
        assert isinstance(create_endpoint, EndpointConfig)
        assert create_endpoint.auth_level == AuthLevel.PUBLIC

        read_endpoint = config.get_endpoint_config(CRUDOperation.READ)
        assert read_endpoint is not None
        assert isinstance(read_endpoint, EndpointConfig)
        assert read_endpoint.auth_level == AuthLevel.OWNER

    def test_auth_level_persists_across_registry_access(self, registry: ModelRegistry) -> None:
        """Test that auth levels persist when accessing registry multiple times."""

        @crud_model(
            table_name="persistence_test",
            auth={CRUDOperation.CREATE: AuthLevel.ADMIN},
        )
        class PersistenceTest(MockDocument):
            """Persistence test model."""

        # Access multiple times
        config1 = registry.get_model_config("PersistenceTest")
        config2 = registry.get_model_config("PersistenceTest")
        config3 = ModelRegistry().get_model_config("PersistenceTest")  # Singleton

        assert config1 is config2 is config3  # Same instance
        assert config1 is not None
        assert config1.get_auth_level(CRUDOperation.CREATE) == AuthLevel.ADMIN

    def test_different_models_different_auth_levels(self, registry: ModelRegistry) -> None:
        """Test that different models can have different auth levels."""

        @crud_model(table_name="public_model", auth=AuthLevel.PUBLIC)
        class PublicModel(MockDocument):
            """Public model."""

        @crud_model(table_name="admin_model", auth=AuthLevel.ADMIN)
        class AdminModel(MockDocument):
            """Admin model."""

        @crud_model(
            table_name="mixed_model",
            auth={
                CRUDOperation.CREATE: AuthLevel.PUBLIC,
                CRUDOperation.DELETE: AuthLevel.ADMIN,
            },
        )
        class MixedModel(MockDocument):
            """Mixed model."""

        public_config = registry.get_model_config("PublicModel")
        admin_config = registry.get_model_config("AdminModel")
        mixed_config = registry.get_model_config("MixedModel")

        assert public_config is not None
        assert admin_config is not None
        assert mixed_config is not None

        # Verify each model has its own auth configuration
        assert public_config.get_auth_level(CRUDOperation.READ) == AuthLevel.PUBLIC
        assert admin_config.get_auth_level(CRUDOperation.READ) == AuthLevel.ADMIN
        assert mixed_config.get_auth_level(CRUDOperation.CREATE) == AuthLevel.PUBLIC
        assert mixed_config.get_auth_level(CRUDOperation.DELETE) == AuthLevel.ADMIN


@pytest.mark.unit
class TestAuthLevelIntegration:
    """Integration tests for auth levels with other decorator features."""

    def test_auth_level_with_endpoint_config(self, registry: ModelRegistry) -> None:
        """Test auth level can be overridden with explicit EndpointConfig."""

        @crud_model(
            table_name="override_test",
            auth=AuthLevel.PUBLIC,  # Default for all
            endpoints={
                # Override CREATE with explicit config
                CRUDOperation.CREATE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.ADMIN,
                    rate_limit=10,
                ),
                # Explicitly enable READ with default auth
                CRUDOperation.READ: True,
                CRUDOperation.UPDATE: True,
            },
        )
        class OverrideTest(MockDocument):
            """Override test model."""

        config = registry.get_model_config("OverrideTest")
        assert config is not None

        # CREATE should use the explicit EndpointConfig auth level
        create_endpoint = config.get_endpoint_config(CRUDOperation.CREATE)
        assert create_endpoint is not None
        assert create_endpoint.auth_level == AuthLevel.ADMIN
        assert create_endpoint.rate_limit == 10

        # Other explicitly enabled operations should use the default PUBLIC
        assert config.get_auth_level(CRUDOperation.READ) == AuthLevel.PUBLIC
        assert config.get_auth_level(CRUDOperation.UPDATE) == AuthLevel.PUBLIC

    def test_auth_level_with_disabled_endpoints(self, registry: ModelRegistry) -> None:
        """Test auth level interaction with disabled endpoints."""

        @crud_model(
            table_name="disabled_test",
            auth={
                CRUDOperation.CREATE: AuthLevel.PUBLIC,
                CRUDOperation.UPDATE: AuthLevel.OWNER,
                CRUDOperation.DELETE: AuthLevel.ADMIN,
            },
            endpoints={
                CRUDOperation.CREATE: True,
                CRUDOperation.READ: True,
                CRUDOperation.UPDATE: False,  # Disabled
                CRUDOperation.DELETE: False,  # Disabled
                CRUDOperation.LIST: True,
            },
        )
        class DisabledTest(MockDocument):
            """Disabled test model."""

        config = registry.get_model_config("DisabledTest")
        assert config is not None

        # Enabled endpoints should have their auth levels
        assert config.is_endpoint_enabled(CRUDOperation.CREATE)
        assert config.get_auth_level(CRUDOperation.CREATE) == AuthLevel.PUBLIC

        # Disabled endpoints should not be in config
        assert not config.is_endpoint_enabled(CRUDOperation.UPDATE)
        assert not config.is_endpoint_enabled(CRUDOperation.DELETE)

    def test_auth_level_with_all_decorator_params(self, registry: ModelRegistry) -> None:
        """Test auth levels work with all other decorator parameters."""

        @crud_model(
            table_name="full_config",
            auth={
                CRUDOperation.CREATE: AuthLevel.AUTHENTICATED,
                CRUDOperation.READ: AuthLevel.PUBLIC,
                CRUDOperation.UPDATE: AuthLevel.OWNER,
                CRUDOperation.DELETE: AuthLevel.ADMIN,
                CRUDOperation.LIST: AuthLevel.PUBLIC,
            },
            soft_delete=True,
            admin_ui=True,
            searchable_fields=["name", "description"],
            filterable_fields=["status", "category"],
            sortable_fields=["created_at", "name"],
            metadata={"version": "1.0"},
        )
        class FullConfig(MockDocument):
            """Full configuration model."""

        config = registry.get_model_config("FullConfig")
        assert config is not None

        # Verify auth levels
        assert config.get_auth_level(CRUDOperation.CREATE) == AuthLevel.AUTHENTICATED
        assert config.get_auth_level(CRUDOperation.READ) == AuthLevel.PUBLIC
        assert config.get_auth_level(CRUDOperation.UPDATE) == AuthLevel.OWNER
        assert config.get_auth_level(CRUDOperation.DELETE) == AuthLevel.ADMIN
        assert config.get_auth_level(CRUDOperation.LIST) == AuthLevel.PUBLIC

        # Verify other settings are preserved
        assert config.soft_delete is True
        assert config.admin_ui is True
        assert config.searchable_fields == ["name", "description"]
        assert config.filterable_fields == ["status", "category"]
        assert config.sortable_fields == ["created_at", "name"]
        assert config.metadata == {"version": "1.0"}


@pytest.mark.unit
class TestAuthLevelEdgeCases:
    """Tests for edge cases in auth level handling."""

    def test_empty_auth_dict_uses_all_defaults(self, registry: ModelRegistry) -> None:
        """Test that empty auth dict results in all defaults."""

        @crud_model(table_name="empty_dict", auth={})
        class EmptyDict(MockDocument):
            """Empty dict model."""

        config = registry.get_model_config("EmptyDict")
        assert config is not None

        # All should use default AUTHENTICATED
        for operation in CRUDOperation:
            assert config.get_auth_level(operation) == AuthLevel.AUTHENTICATED

    def test_auth_level_immutability(self, registry: ModelRegistry) -> None:
        """Test that auth levels cannot be changed after registration."""

        @crud_model(table_name="immutable_test", auth=AuthLevel.PUBLIC)
        class ImmutableTest(MockDocument):
            """Immutable test model."""

        config = registry.get_model_config("ImmutableTest")
        assert config is not None

        # Try to modify - should fail because dataclass is frozen
        with pytest.raises((AttributeError, TypeError)):
            config.endpoints[CRUDOperation.CREATE].auth_level = AuthLevel.ADMIN  # type: ignore[misc]

    def test_auth_level_with_custom_permission(self, registry: ModelRegistry) -> None:
        """Test CUSTOM auth level with custom permission function."""

        def custom_permission(user: object, resource: object) -> bool:
            """Custom permission checker."""
            return True

        @crud_model(
            table_name="custom_perm",
            endpoints={
                CRUDOperation.READ: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.CUSTOM,
                    custom_permission=custom_permission,
                ),
            },
        )
        class CustomPerm(MockDocument):
            """Custom permission model."""

        config = registry.get_model_config("CustomPerm")
        assert config is not None

        read_endpoint = config.get_endpoint_config(CRUDOperation.READ)
        assert read_endpoint is not None
        assert read_endpoint.auth_level == AuthLevel.CUSTOM
        assert read_endpoint.custom_permission is custom_permission
        assert callable(read_endpoint.custom_permission)
