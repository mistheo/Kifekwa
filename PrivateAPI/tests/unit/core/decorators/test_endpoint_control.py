"""
Comprehensive tests for endpoint enable/disable functionality in @crud_model.

Tests the endpoints parameter dict, enabled/disabled configuration per operation,
and conditional endpoint generation.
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
class TestEndpointParameterBasics:
    """Tests for basic endpoints parameter functionality."""

    def test_no_endpoints_param_enables_all(self, registry: ModelRegistry) -> None:
        """Test that omitting endpoints parameter enables all CRUD operations."""

        @crud_model(table_name="all_enabled")
        class AllEnabled(MockDocument):
            """Model with all endpoints enabled by default."""

        config = registry.get_model_config("AllEnabled")
        assert config is not None

        # All CRUD operations should be enabled
        for operation in CRUDOperation:
            assert config.is_endpoint_enabled(operation), f"{operation} should be enabled"
            assert operation in config.endpoints

    def test_empty_endpoints_dict_enables_all(self, registry: ModelRegistry) -> None:
        """Test that empty endpoints dict enables all operations."""

        @crud_model(table_name="empty_dict", endpoints={})
        class EmptyDict(MockDocument):
            """Model with empty endpoints dict."""

        config = registry.get_model_config("EmptyDict")
        assert config is not None

        # Should behave same as no endpoints parameter
        for operation in CRUDOperation:
            assert config.is_endpoint_enabled(operation)

    def test_endpoints_dict_accepts_bool(self, registry: ModelRegistry) -> None:
        """Test that endpoints dict accepts boolean values."""

        @crud_model(
            table_name="bool_endpoints",
            endpoints={
                CRUDOperation.CREATE: True,
                CRUDOperation.READ: True,
                CRUDOperation.UPDATE: False,
                CRUDOperation.DELETE: False,
                CRUDOperation.LIST: True,
            },
        )
        class BoolEndpoints(MockDocument):
            """Model with boolean endpoint configuration."""

        config = registry.get_model_config("BoolEndpoints")
        assert config is not None

        # Check enabled endpoints
        assert config.is_endpoint_enabled(CRUDOperation.CREATE)
        assert config.is_endpoint_enabled(CRUDOperation.READ)
        assert config.is_endpoint_enabled(CRUDOperation.LIST)

        # Check disabled endpoints
        assert not config.is_endpoint_enabled(CRUDOperation.UPDATE)
        assert not config.is_endpoint_enabled(CRUDOperation.DELETE)

    def test_endpoints_dict_accepts_endpoint_config(self, registry: ModelRegistry) -> None:
        """Test that endpoints dict accepts EndpointConfig objects."""

        @crud_model(
            table_name="config_endpoints",
            endpoints={
                CRUDOperation.CREATE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.AUTHENTICATED,
                ),
                CRUDOperation.DELETE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.ADMIN,
                    rate_limit=5,
                ),
            },
        )
        class ConfigEndpoints(MockDocument):
            """Model with EndpointConfig objects."""

        config = registry.get_model_config("ConfigEndpoints")
        assert config is not None

        # Verify EndpointConfig objects are used
        create_endpoint = config.get_endpoint_config(CRUDOperation.CREATE)
        assert create_endpoint is not None
        assert isinstance(create_endpoint, EndpointConfig)
        assert create_endpoint.enabled is True
        assert create_endpoint.auth_level == AuthLevel.AUTHENTICATED

        delete_endpoint = config.get_endpoint_config(CRUDOperation.DELETE)
        assert delete_endpoint is not None
        assert delete_endpoint.auth_level == AuthLevel.ADMIN
        assert delete_endpoint.rate_limit == 5

    def test_endpoints_dict_mixed_types(self, registry: ModelRegistry) -> None:
        """Test that endpoints dict can mix bool and EndpointConfig."""

        @crud_model(
            table_name="mixed_endpoints",
            endpoints={
                CRUDOperation.CREATE: True,  # Bool
                CRUDOperation.READ: EndpointConfig(  # EndpointConfig
                    enabled=True,
                    auth_level=AuthLevel.PUBLIC,
                ),
                CRUDOperation.UPDATE: False,  # Bool (disabled)
                CRUDOperation.DELETE: EndpointConfig(  # EndpointConfig
                    enabled=True,
                    auth_level=AuthLevel.ADMIN,
                ),
            },
        )
        class MixedEndpoints(MockDocument):
            """Model with mixed endpoint types."""

        config = registry.get_model_config("MixedEndpoints")
        assert config is not None

        # Bool true
        assert config.is_endpoint_enabled(CRUDOperation.CREATE)

        # EndpointConfig
        assert config.is_endpoint_enabled(CRUDOperation.READ)
        read_endpoint = config.get_endpoint_config(CRUDOperation.READ)
        assert read_endpoint is not None
        assert read_endpoint.auth_level == AuthLevel.PUBLIC

        # Bool false
        assert not config.is_endpoint_enabled(CRUDOperation.UPDATE)

        # EndpointConfig with admin
        assert config.is_endpoint_enabled(CRUDOperation.DELETE)
        delete_endpoint = config.get_endpoint_config(CRUDOperation.DELETE)
        assert delete_endpoint is not None
        assert delete_endpoint.auth_level == AuthLevel.ADMIN


@pytest.mark.unit
class TestEndpointEnableDisable:
    """Tests for enabling and disabling specific endpoints."""

    def test_disable_all_write_operations(self, registry: ModelRegistry) -> None:
        """Test disabling all write operations (read-only model)."""

        @crud_model(
            table_name="read_only",
            endpoints={
                CRUDOperation.CREATE: False,
                CRUDOperation.READ: True,
                CRUDOperation.UPDATE: False,
                CRUDOperation.DELETE: False,
                CRUDOperation.LIST: True,
            },
        )
        class ReadOnly(MockDocument):
            """Read-only model."""

        config = registry.get_model_config("ReadOnly")
        assert config is not None

        # Only read operations enabled
        assert config.is_endpoint_enabled(CRUDOperation.READ)
        assert config.is_endpoint_enabled(CRUDOperation.LIST)

        # Write operations disabled
        assert not config.is_endpoint_enabled(CRUDOperation.CREATE)
        assert not config.is_endpoint_enabled(CRUDOperation.UPDATE)
        assert not config.is_endpoint_enabled(CRUDOperation.DELETE)

    def test_disable_all_read_operations(self, registry: ModelRegistry) -> None:
        """Test disabling all read operations (write-only model)."""

        @crud_model(
            table_name="write_only",
            endpoints={
                CRUDOperation.CREATE: True,
                CRUDOperation.READ: False,
                CRUDOperation.UPDATE: True,
                CRUDOperation.DELETE: True,
                CRUDOperation.LIST: False,
            },
        )
        class WriteOnly(MockDocument):
            """Write-only model."""

        config = registry.get_model_config("WriteOnly")
        assert config is not None

        # Write operations enabled
        assert config.is_endpoint_enabled(CRUDOperation.CREATE)
        assert config.is_endpoint_enabled(CRUDOperation.UPDATE)
        assert config.is_endpoint_enabled(CRUDOperation.DELETE)

        # Read operations disabled
        assert not config.is_endpoint_enabled(CRUDOperation.READ)
        assert not config.is_endpoint_enabled(CRUDOperation.LIST)

    def test_enable_only_single_operation(self, registry: ModelRegistry) -> None:
        """Test enabling only a single operation."""

        @crud_model(
            table_name="single_op",
            endpoints={
                CRUDOperation.CREATE: True,
                CRUDOperation.READ: False,
                CRUDOperation.UPDATE: False,
                CRUDOperation.DELETE: False,
                CRUDOperation.LIST: False,
            },
        )
        class SingleOp(MockDocument):
            """Model with only CREATE enabled."""

        config = registry.get_model_config("SingleOp")
        assert config is not None

        # Only CREATE enabled
        assert config.is_endpoint_enabled(CRUDOperation.CREATE)
        assert not config.is_endpoint_enabled(CRUDOperation.READ)
        assert not config.is_endpoint_enabled(CRUDOperation.UPDATE)
        assert not config.is_endpoint_enabled(CRUDOperation.DELETE)
        assert not config.is_endpoint_enabled(CRUDOperation.LIST)

    def test_disable_only_delete_operation(self, registry: ModelRegistry) -> None:
        """Test disabling only DELETE (soft-delete only scenario)."""

        @crud_model(
            table_name="no_hard_delete",
            endpoints={
                CRUDOperation.CREATE: True,
                CRUDOperation.READ: True,
                CRUDOperation.UPDATE: True,
                CRUDOperation.DELETE: False,  # Disable hard delete
                CRUDOperation.LIST: True,
            },
            soft_delete=True,
        )
        class NoHardDelete(MockDocument):
            """Model without hard delete endpoint."""

        config = registry.get_model_config("NoHardDelete")
        assert config is not None

        # All except DELETE should be enabled
        assert config.is_endpoint_enabled(CRUDOperation.CREATE)
        assert config.is_endpoint_enabled(CRUDOperation.READ)
        assert config.is_endpoint_enabled(CRUDOperation.UPDATE)
        assert config.is_endpoint_enabled(CRUDOperation.LIST)

        # DELETE disabled
        assert not config.is_endpoint_enabled(CRUDOperation.DELETE)

        # Verify soft delete is still enabled at model level
        assert config.soft_delete is True


@pytest.mark.unit
class TestConditionalGeneration:
    """Tests for conditional endpoint generation logic."""

    def test_disabled_endpoint_not_in_config_dict(self, registry: ModelRegistry) -> None:
        """Test that disabled endpoints are not added to config.endpoints dict."""

        @crud_model(
            table_name="conditional",
            endpoints={
                CRUDOperation.CREATE: True,
                CRUDOperation.UPDATE: False,
                CRUDOperation.DELETE: False,
            },
        )
        class Conditional(MockDocument):
            """Conditional model."""

        config = registry.get_model_config("Conditional")
        assert config is not None

        # Enabled endpoints should be in dict
        assert CRUDOperation.CREATE in config.endpoints

        # Disabled endpoints should NOT be in dict
        assert CRUDOperation.UPDATE not in config.endpoints
        assert CRUDOperation.DELETE not in config.endpoints

    def test_get_endpoint_config_returns_none_for_disabled(self, registry: ModelRegistry) -> None:
        """Test that get_endpoint_config returns None for disabled endpoints."""

        @crud_model(
            table_name="disabled_check",
            endpoints={
                CRUDOperation.CREATE: True,
                CRUDOperation.DELETE: False,
            },
        )
        class DisabledCheck(MockDocument):
            """Disabled check model."""

        config = registry.get_model_config("DisabledCheck")
        assert config is not None

        # Enabled endpoint returns config
        create_config = config.get_endpoint_config(CRUDOperation.CREATE)
        assert create_config is not None

        # Disabled endpoint returns None
        delete_config = config.get_endpoint_config(CRUDOperation.DELETE)
        assert delete_config is None

    def test_partial_endpoint_specification(self, registry: ModelRegistry) -> None:
        """Test that specifying some endpoints enables only those explicitly specified."""

        @crud_model(
            table_name="partial",
            endpoints={
                CRUDOperation.READ: True,
                CRUDOperation.LIST: True,
            },
        )
        class Partial(MockDocument):
            """Partially specified endpoints."""

        config = registry.get_model_config("Partial")
        assert config is not None

        # Explicitly enabled
        assert config.is_endpoint_enabled(CRUDOperation.READ)
        assert config.is_endpoint_enabled(CRUDOperation.LIST)

        # Not specified when dict is provided = not enabled
        assert not config.is_endpoint_enabled(CRUDOperation.CREATE)
        assert not config.is_endpoint_enabled(CRUDOperation.UPDATE)
        assert not config.is_endpoint_enabled(CRUDOperation.DELETE)

    def test_endpoint_config_with_disabled_flag(self, registry: ModelRegistry) -> None:
        """Test EndpointConfig with enabled=False is treated as disabled."""

        @crud_model(
            table_name="explicit_disabled",
            endpoints={
                CRUDOperation.CREATE: EndpointConfig(enabled=False),
                CRUDOperation.READ: EndpointConfig(enabled=True),
            },
        )
        class ExplicitDisabled(MockDocument):
            """Explicitly disabled with EndpointConfig."""

        config = registry.get_model_config("ExplicitDisabled")
        assert config is not None

        # enabled=False in EndpointConfig should disable
        assert not config.is_endpoint_enabled(CRUDOperation.CREATE)

        # enabled=True should enable
        assert config.is_endpoint_enabled(CRUDOperation.READ)


@pytest.mark.unit
class TestEndpointIntegration:
    """Integration tests for endpoints with other decorator features."""

    def test_endpoints_with_auth_levels(self, registry: ModelRegistry) -> None:
        """Test that endpoints work correctly with auth level configuration."""

        @crud_model(
            table_name="auth_endpoints",
            auth={
                CRUDOperation.CREATE: AuthLevel.PUBLIC,
                CRUDOperation.READ: AuthLevel.AUTHENTICATED,
                CRUDOperation.UPDATE: AuthLevel.OWNER,
                CRUDOperation.DELETE: AuthLevel.ADMIN,
            },
            endpoints={
                CRUDOperation.CREATE: True,
                CRUDOperation.READ: True,
                CRUDOperation.UPDATE: True,
                CRUDOperation.DELETE: False,  # Disabled despite auth config
            },
        )
        class AuthEndpoints(MockDocument):
            """Auth with selective endpoints."""

        config = registry.get_model_config("AuthEndpoints")
        assert config is not None

        # Enabled endpoints have correct auth
        assert config.get_auth_level(CRUDOperation.CREATE) == AuthLevel.PUBLIC
        assert config.get_auth_level(CRUDOperation.READ) == AuthLevel.AUTHENTICATED
        assert config.get_auth_level(CRUDOperation.UPDATE) == AuthLevel.OWNER

        # Disabled endpoint not in config
        assert not config.is_endpoint_enabled(CRUDOperation.DELETE)

    def test_endpoints_with_rate_limiting(self, registry: ModelRegistry) -> None:
        """Test endpoints with rate limiting configuration."""

        @crud_model(
            table_name="rate_limited",
            endpoints={
                CRUDOperation.CREATE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.AUTHENTICATED,
                    rate_limit=100,
                ),
                CRUDOperation.UPDATE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.OWNER,
                    rate_limit=50,
                ),
                CRUDOperation.DELETE: False,  # No rate limit, disabled
            },
        )
        class RateLimited(MockDocument):
            """Rate limited endpoints."""

        config = registry.get_model_config("RateLimited")
        assert config is not None

        # Check rate limits on enabled endpoints
        create_endpoint = config.get_endpoint_config(CRUDOperation.CREATE)
        assert create_endpoint is not None
        assert create_endpoint.rate_limit == 100

        update_endpoint = config.get_endpoint_config(CRUDOperation.UPDATE)
        assert update_endpoint is not None
        assert update_endpoint.rate_limit == 50

        # Disabled endpoint has no config
        assert not config.is_endpoint_enabled(CRUDOperation.DELETE)

    def test_endpoints_with_all_decorator_params(self, registry: ModelRegistry) -> None:
        """Test endpoints work with all other decorator parameters."""

        @crud_model(
            table_name="full_integration",
            auth=AuthLevel.AUTHENTICATED,
            endpoints={
                CRUDOperation.CREATE: True,
                CRUDOperation.READ: True,
                CRUDOperation.UPDATE: True,
                CRUDOperation.DELETE: False,
                CRUDOperation.LIST: True,
            },
            soft_delete=True,
            admin_ui=True,
            searchable_fields=["name", "description"],
            filterable_fields=["status"],
            sortable_fields=["created_at"],
            metadata={"version": "1.0"},
        )
        class FullIntegration(MockDocument):
            """Full integration test."""

        config = registry.get_model_config("FullIntegration")
        assert config is not None

        # Verify endpoints
        assert config.is_endpoint_enabled(CRUDOperation.CREATE)
        assert config.is_endpoint_enabled(CRUDOperation.READ)
        assert config.is_endpoint_enabled(CRUDOperation.UPDATE)
        assert not config.is_endpoint_enabled(CRUDOperation.DELETE)
        assert config.is_endpoint_enabled(CRUDOperation.LIST)

        # Verify other settings preserved
        assert config.soft_delete is True
        assert config.admin_ui is True
        assert config.searchable_fields == ["name", "description"]
        assert config.metadata == {"version": "1.0"}


@pytest.mark.unit
class TestEndpointUseCases:
    """Tests for real-world endpoint use cases."""

    def test_audit_log_model(self, registry: ModelRegistry) -> None:
        """Test audit log: create and read only, no updates or deletes."""

        @crud_model(
            table_name="audit_logs",
            endpoints={
                CRUDOperation.CREATE: True,
                CRUDOperation.READ: True,
                CRUDOperation.UPDATE: False,
                CRUDOperation.DELETE: False,
                CRUDOperation.LIST: True,
            },
            soft_delete=False,
            auth=AuthLevel.ADMIN,
        )
        class AuditLog(MockDocument):
            """Immutable audit log."""

        config = registry.get_model_config("AuditLog")
        assert config is not None

        assert config.is_endpoint_enabled(CRUDOperation.CREATE)
        assert config.is_endpoint_enabled(CRUDOperation.READ)
        assert config.is_endpoint_enabled(CRUDOperation.LIST)
        assert not config.is_endpoint_enabled(CRUDOperation.UPDATE)
        assert not config.is_endpoint_enabled(CRUDOperation.DELETE)
        assert config.soft_delete is False

    def test_public_content_model(self, registry: ModelRegistry) -> None:
        """Test public content: read and list only for public."""

        @crud_model(
            table_name="blog_posts",
            auth={
                CRUDOperation.CREATE: AuthLevel.ADMIN,
                CRUDOperation.READ: AuthLevel.PUBLIC,
                CRUDOperation.UPDATE: AuthLevel.ADMIN,
                CRUDOperation.DELETE: AuthLevel.ADMIN,
                CRUDOperation.LIST: AuthLevel.PUBLIC,
            },
            endpoints={
                CRUDOperation.CREATE: True,
                CRUDOperation.READ: True,
                CRUDOperation.UPDATE: True,
                CRUDOperation.DELETE: True,
                CRUDOperation.LIST: True,
            },
        )
        class BlogPost(MockDocument):
            """Public blog posts."""

        config = registry.get_model_config("BlogPost")
        assert config is not None

        # All enabled
        for operation in CRUDOperation:
            assert config.is_endpoint_enabled(operation)

        # But with different auth levels
        assert config.get_auth_level(CRUDOperation.READ) == AuthLevel.PUBLIC
        assert config.get_auth_level(CRUDOperation.LIST) == AuthLevel.PUBLIC
        assert config.get_auth_level(CRUDOperation.CREATE) == AuthLevel.ADMIN
        assert config.get_auth_level(CRUDOperation.UPDATE) == AuthLevel.ADMIN
        assert config.get_auth_level(CRUDOperation.DELETE) == AuthLevel.ADMIN

    def test_api_key_model(self, registry: ModelRegistry) -> None:
        """Test API keys: create, read, delete only (no update for security)."""

        @crud_model(
            table_name="api_keys",
            endpoints={
                CRUDOperation.CREATE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.AUTHENTICATED,
                    rate_limit=10,
                ),
                CRUDOperation.READ: True,
                CRUDOperation.UPDATE: False,  # Security: can't modify keys
                CRUDOperation.DELETE: EndpointConfig(
                    enabled=True,
                    auth_level=AuthLevel.OWNER,
                ),
                CRUDOperation.LIST: True,
            },
        )
        class ApiKey(MockDocument):
            """API key model."""

        config = registry.get_model_config("ApiKey")
        assert config is not None

        assert config.is_endpoint_enabled(CRUDOperation.CREATE)
        assert config.is_endpoint_enabled(CRUDOperation.READ)
        assert not config.is_endpoint_enabled(CRUDOperation.UPDATE)  # Security
        assert config.is_endpoint_enabled(CRUDOperation.DELETE)
        assert config.is_endpoint_enabled(CRUDOperation.LIST)

        # Verify rate limiting
        create_endpoint = config.get_endpoint_config(CRUDOperation.CREATE)
        assert create_endpoint is not None
        assert create_endpoint.rate_limit == 10
