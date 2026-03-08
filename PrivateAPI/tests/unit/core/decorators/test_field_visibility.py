"""
Unit tests for @field_visibility decorator.

Tests the field visibility decorator for controlling field access at different
visibility levels (public, users, owner, admin) and groups.
"""

from __future__ import annotations

import pytest

from app.core.decorators import crud_model, field_visibility
from app.core.registry import FieldVisibilityConfig, ModelRegistry


# Mock model classes for testing
class MockProduct:
    """Mock Product model for testing."""

    id: str
    name: str
    price: float


class MockArticle:
    """Mock Article model for testing."""

    id: str
    title: str
    content: str


class MockProfile:
    """Mock Profile model for testing."""

    id: str
    email: str


class MockDocument:
    """Mock Document model for testing."""

    id: str
    title: str


@pytest.fixture
def registry() -> ModelRegistry:
    """Create a fresh ModelRegistry instance for each test."""
    # Clear singleton instance before each test
    from app.utils.singleton import SingletonMeta

    SingletonMeta.clear_instance(ModelRegistry)
    return ModelRegistry()


@pytest.mark.unit
class TestFieldVisibilityBasic:
    """Tests for basic @field_visibility decorator functionality."""

    def test_field_visibility_with_all_levels(self, registry: ModelRegistry) -> None:
        """Test field_visibility decorator with all visibility levels."""

        @crud_model(table_name="products")
        @field_visibility(
            public=["id", "name"],
            users=["id", "name", "price"],
            owner=["id", "name", "price", "cost"],
            admin=["id", "name", "price", "cost", "created_at"],
        )
        class Product(MockProduct):
            pass

        # Verify model is registered
        assert registry.has_model("Product")

        # Get config and verify field_visibility is set
        config = registry.get_model_config("Product")
        assert config is not None
        assert config.field_visibility is not None
        assert "config" in config.field_visibility
        assert "default" in config.field_visibility
        assert "strict" in config.field_visibility

        # Verify FieldVisibilityConfig
        vis_config: FieldVisibilityConfig = config.field_visibility["config"]
        assert vis_config.public == ["id", "name"]
        assert vis_config.users == ["id", "name", "price"]
        assert vis_config.owner == ["id", "name", "price", "cost"]
        assert vis_config.admin == ["id", "name", "price", "cost", "created_at"]

    def test_field_visibility_with_public_only(self, registry: ModelRegistry) -> None:
        """Test field_visibility with only public level."""

        @crud_model(table_name="articles")
        @field_visibility(public=["id", "title"])
        class Article(MockArticle):
            pass

        config = registry.get_model_config("Article")
        assert config is not None
        assert config.field_visibility is not None

        vis_config: FieldVisibilityConfig = config.field_visibility["config"]
        assert vis_config.public == ["id", "title"]
        assert vis_config.users == []
        assert vis_config.owner == []
        assert vis_config.admin == []

    def test_field_visibility_with_groups(self, registry: ModelRegistry) -> None:
        """Test field_visibility with user groups."""

        @crud_model(table_name="documents")
        @field_visibility(
            public=["id", "title"],
            users=["id", "title", "content"],
            groups={"premium": ["premium_content"], "vip": ["vip_notes", "analytics"]},
        )
        class Document(MockDocument):
            pass

        config = registry.get_model_config("Document")
        assert config is not None
        assert config.field_visibility is not None

        vis_config: FieldVisibilityConfig = config.field_visibility["config"]
        assert vis_config.public == ["id", "title"]
        assert vis_config.users == ["id", "title", "content"]
        assert vis_config.groups == {
            "premium": ["premium_content"],
            "vip": ["vip_notes", "analytics"],
        }

    def test_field_visibility_empty_config(self, registry: ModelRegistry) -> None:
        """Test field_visibility with no fields configured."""

        @crud_model(table_name="profiles")
        @field_visibility()
        class Profile(MockProfile):
            pass

        config = registry.get_model_config("Profile")
        assert config is not None
        assert config.field_visibility is not None

        vis_config: FieldVisibilityConfig = config.field_visibility["config"]
        assert vis_config.public == []
        assert vis_config.users == []
        assert vis_config.owner == []
        assert vis_config.admin == []
        assert vis_config.groups == {}


@pytest.mark.unit
class TestFieldVisibilityDefault:
    """Tests for default parameter in @field_visibility."""

    def test_field_visibility_with_default_users(self, registry: ModelRegistry) -> None:
        """Test field_visibility with default='users'."""

        @crud_model(table_name="products")
        @field_visibility(
            public=["id", "name"],
            users=["id", "name", "price"],
            default="users",
        )
        class Product(MockProduct):
            pass

        config = registry.get_model_config("Product")
        assert config is not None
        assert config.field_visibility is not None
        assert config.field_visibility["default"] == "users"

    def test_field_visibility_with_default_public(self, registry: ModelRegistry) -> None:
        """Test field_visibility with default='public'."""

        @crud_model(table_name="articles")
        @field_visibility(
            public=["id", "title"],
            default="public",
        )
        class Article(MockArticle):
            pass

        config = registry.get_model_config("Article")
        assert config is not None
        assert config.field_visibility["default"] == "public"

    def test_field_visibility_with_default_owner(self, registry: ModelRegistry) -> None:
        """Test field_visibility with default='owner'."""

        @crud_model(table_name="profiles")
        @field_visibility(
            owner=["id", "email", "phone"],
            default="owner",
        )
        class Profile(MockProfile):
            pass

        config = registry.get_model_config("Profile")
        assert config is not None
        assert config.field_visibility["default"] == "owner"

    def test_field_visibility_with_default_admin(self, registry: ModelRegistry) -> None:
        """Test field_visibility with default='admin'."""

        @crud_model(table_name="documents")
        @field_visibility(
            admin=["id", "content", "metadata"],
            default="admin",
        )
        class Document(MockDocument):
            pass

        config = registry.get_model_config("Document")
        assert config is not None
        assert config.field_visibility["default"] == "admin"

    def test_field_visibility_invalid_default(self, registry: ModelRegistry) -> None:  # noqa: ARG002
        """Test field_visibility raises error for invalid default level."""
        with pytest.raises(ValueError, match="Invalid default level"):

            @crud_model(table_name="products")
            @field_visibility(
                public=["id", "name"],
                default="invalid_level",  # Invalid!
            )
            class Product(MockProduct):
                pass

    def test_field_visibility_no_default(self, registry: ModelRegistry) -> None:
        """Test field_visibility without default parameter."""

        @crud_model(table_name="products")
        @field_visibility(public=["id", "name"])
        class Product(MockProduct):
            pass

        config = registry.get_model_config("Product")
        assert config is not None
        assert config.field_visibility["default"] is None


@pytest.mark.unit
class TestFieldVisibilityStrict:
    """Tests for strict parameter in @field_visibility."""

    def test_field_visibility_strict_true(self, registry: ModelRegistry) -> None:
        """Test field_visibility with strict=True."""

        @crud_model(table_name="products")
        @field_visibility(
            public=["id"],
            users=["id", "name"],  # Must explicitly include "id" again
            strict=True,
        )
        class Product(MockProduct):
            pass

        config = registry.get_model_config("Product")
        assert config is not None
        assert config.field_visibility["strict"] is True

    def test_field_visibility_strict_false(self, registry: ModelRegistry) -> None:
        """Test field_visibility with strict=False (default)."""

        @crud_model(table_name="articles")
        @field_visibility(
            public=["id"],
            users=["name"],  # In non-strict mode, can inherit from lower levels
            strict=False,
        )
        class Article(MockArticle):
            pass

        config = registry.get_model_config("Article")
        assert config is not None
        assert config.field_visibility["strict"] is False

    def test_field_visibility_strict_default(self, registry: ModelRegistry) -> None:
        """Test field_visibility strict defaults to False."""

        @crud_model(table_name="profiles")
        @field_visibility(public=["id", "name"])
        class Profile(MockProfile):
            pass

        config = registry.get_model_config("Profile")
        assert config is not None
        assert config.field_visibility["strict"] is False


@pytest.mark.unit
class TestFieldVisibilityDecoratorOrder:
    """Tests for decorator application order."""

    def test_field_visibility_before_crud_model(self, registry: ModelRegistry) -> None:
        """Test that field_visibility works when applied before crud_model."""

        @crud_model(table_name="products")
        @field_visibility(public=["id", "name"])
        class Product(MockProduct):
            pass

        config = registry.get_model_config("Product")
        assert config is not None
        assert config.field_visibility is not None

    def test_field_visibility_without_crud_model(self, registry: ModelRegistry) -> None:
        """Test that field_visibility stores config on class when model not registered."""

        @field_visibility(public=["id", "name"])
        class Product(MockProduct):
            pass

        # Should not raise error, but should store config on class
        assert hasattr(Product, "_field_visibility_config")
        config_dict = Product._field_visibility_config  # type: ignore[attr-defined]  # noqa: SLF001
        assert "config" in config_dict
        assert "default" in config_dict
        assert "strict" in config_dict

        # Model should not be in registry yet
        assert not registry.has_model("Product")


@pytest.mark.unit
class TestFieldVisibilityConfigMethods:
    """Tests for FieldVisibilityConfig methods with decorator."""

    def test_get_fields_for_level(self, registry: ModelRegistry) -> None:
        """Test get_fields_for_level method on decorated model."""

        @crud_model(table_name="products")
        @field_visibility(
            public=["id", "name"],
            users=["id", "name", "price"],
            owner=["id", "name", "price", "cost"],
        )
        class Product(MockProduct):
            pass

        config = registry.get_model_config("Product")
        assert config is not None
        vis_config: FieldVisibilityConfig = config.field_visibility["config"]

        assert vis_config.get_fields_for_level("public") == ["id", "name"]
        assert vis_config.get_fields_for_level("users") == ["id", "name", "price"]
        assert vis_config.get_fields_for_level("owner") == ["id", "name", "price", "cost"]
        assert vis_config.get_fields_for_level("admin") == []

    def test_get_all_listed_fields(self, registry: ModelRegistry) -> None:
        """Test get_all_listed_fields method on decorated model."""

        @crud_model(table_name="documents")
        @field_visibility(
            public=["id", "title"],
            users=["id", "title", "content"],
            groups={"premium": ["premium_content"], "vip": ["vip_notes"]},
        )
        class Document(MockDocument):
            pass

        config = registry.get_model_config("Document")
        assert config is not None
        vis_config: FieldVisibilityConfig = config.field_visibility["config"]

        all_fields = vis_config.get_all_listed_fields()
        # Should contain all unique fields from all levels and groups
        assert "id" in all_fields
        assert "title" in all_fields
        assert "content" in all_fields
        assert "premium_content" in all_fields
        assert "vip_notes" in all_fields
        # Should be sorted
        assert all_fields == sorted(all_fields)


@pytest.mark.unit
class TestFieldVisibilityComplexScenarios:
    """Tests for complex field_visibility scenarios."""

    def test_field_visibility_with_all_parameters(self, registry: ModelRegistry) -> None:
        """Test field_visibility with all parameters specified."""

        @crud_model(table_name="users")
        @field_visibility(
            public=["id", "username", "avatar"],
            users=["id", "username", "avatar", "email", "bio"],
            owner=["id", "username", "avatar", "email", "bio", "phone", "settings"],
            admin=[
                "id",
                "username",
                "avatar",
                "email",
                "bio",
                "phone",
                "settings",
                "created_at",
                "updated_at",
                "last_login",
            ],
            groups={
                "premium": ["premium_features", "discount"],
                "moderator": ["mod_tools"],
            },
            default="users",
            strict=False,
        )
        class User(MockProduct):
            pass

        config = registry.get_model_config("User")
        assert config is not None
        assert config.field_visibility is not None

        vis_config: FieldVisibilityConfig = config.field_visibility["config"]
        assert len(vis_config.public) == 3
        assert len(vis_config.users) == 5
        assert len(vis_config.owner) == 7
        assert len(vis_config.admin) == 10
        assert len(vis_config.groups) == 2
        assert config.field_visibility["default"] == "users"
        assert config.field_visibility["strict"] is False

    def test_field_visibility_multiple_models(self, registry: ModelRegistry) -> None:
        """Test field_visibility on multiple different models."""

        @crud_model(table_name="products")
        @field_visibility(
            public=["id", "name"],
            users=["id", "name", "price"],
        )
        class Product(MockProduct):
            pass

        @crud_model(table_name="articles")
        @field_visibility(
            public=["id", "title", "summary"],
            users=["id", "title", "summary", "content"],
            owner=["id", "title", "summary", "content", "draft_notes"],
        )
        class Article(MockArticle):
            pass

        # Verify both models have independent configs
        product_config = registry.get_model_config("Product")
        article_config = registry.get_model_config("Article")

        assert product_config is not None
        assert article_config is not None

        product_vis: FieldVisibilityConfig = product_config.field_visibility["config"]
        article_vis: FieldVisibilityConfig = article_config.field_visibility["config"]

        assert len(product_vis.public) == 2
        assert len(article_vis.public) == 3
        assert product_vis.public != article_vis.public

    def test_field_visibility_with_empty_levels(self, registry: ModelRegistry) -> None:
        """Test field_visibility with some empty visibility levels."""

        @crud_model(table_name="profiles")
        @field_visibility(
            public=[],  # No public fields
            users=["id", "email"],
            owner=["id", "email", "phone"],
            admin=["id", "email", "phone", "internal_notes"],
        )
        class Profile(MockProfile):
            pass

        config = registry.get_model_config("Profile")
        assert config is not None
        vis_config: FieldVisibilityConfig = config.field_visibility["config"]

        assert vis_config.public == []
        assert len(vis_config.users) == 2
        assert len(vis_config.owner) == 3
        assert len(vis_config.admin) == 4

    def test_field_visibility_preserves_other_config(self, registry: ModelRegistry) -> None:
        """Test that field_visibility preserves other ModelConfig settings."""

        @crud_model(
            table_name="products",
            soft_delete=True,
            admin_ui=True,
            searchable_fields=["name", "description"],
        )
        @field_visibility(
            public=["id", "name"],
            users=["id", "name", "price"],
        )
        class Product(MockProduct):
            pass

        config = registry.get_model_config("Product")
        assert config is not None

        # Verify field_visibility is set
        assert config.field_visibility is not None

        # Verify other config is preserved
        assert config.table_name == "products"
        assert config.soft_delete is True
        assert config.admin_ui is True
        assert config.searchable_fields == ["name", "description"]


@pytest.mark.unit
class TestFieldVisibilityEdgeCases:
    """Tests for edge cases in @field_visibility decorator."""

    def test_field_visibility_with_duplicate_fields_in_level(self, registry: ModelRegistry) -> None:
        """Test field_visibility with duplicate field names in same level."""

        @crud_model(table_name="products")
        @field_visibility(
            public=["id", "name", "id"],  # Duplicate "id"
        )
        class Product(MockProduct):
            pass

        config = registry.get_model_config("Product")
        assert config is not None
        vis_config: FieldVisibilityConfig = config.field_visibility["config"]

        # Should preserve duplicates as-is (list allows duplicates)
        assert vis_config.public == ["id", "name", "id"]

    def test_field_visibility_with_overlapping_levels(self, registry: ModelRegistry) -> None:
        """Test field_visibility with fields appearing in multiple levels."""

        @crud_model(table_name="articles")
        @field_visibility(
            public=["id", "title"],
            users=["id", "title", "content"],  # id and title overlap
            owner=["id", "title", "content", "draft"],  # All overlap
        )
        class Article(MockArticle):
            pass

        config = registry.get_model_config("Article")
        assert config is not None
        vis_config: FieldVisibilityConfig = config.field_visibility["config"]

        # Each level should maintain its own list
        assert vis_config.public == ["id", "title"]
        assert vis_config.users == ["id", "title", "content"]
        assert vis_config.owner == ["id", "title", "content", "draft"]

        # get_all_listed_fields should deduplicate
        all_fields = vis_config.get_all_listed_fields()
        assert all_fields.count("id") == 1
        assert all_fields.count("title") == 1

    def test_field_visibility_with_single_field(self, registry: ModelRegistry) -> None:
        """Test field_visibility with only one field at each level."""

        @crud_model(table_name="profiles")
        @field_visibility(
            public=["id"],
            users=["email"],
            owner=["phone"],
            admin=["notes"],
        )
        class Profile(MockProfile):
            pass

        config = registry.get_model_config("Profile")
        assert config is not None
        vis_config: FieldVisibilityConfig = config.field_visibility["config"]

        assert vis_config.public == ["id"]
        assert vis_config.users == ["email"]
        assert vis_config.owner == ["phone"]
        assert vis_config.admin == ["notes"]

    def test_field_visibility_with_many_fields(self, registry: ModelRegistry) -> None:
        """Test field_visibility with many fields at each level."""
        many_fields = [f"field_{i}" for i in range(50)]

        @crud_model(table_name="documents")
        @field_visibility(
            public=many_fields[:10],
            users=many_fields[:20],
            owner=many_fields[:30],
            admin=many_fields,
        )
        class Document(MockDocument):
            pass

        config = registry.get_model_config("Document")
        assert config is not None
        vis_config: FieldVisibilityConfig = config.field_visibility["config"]

        assert len(vis_config.public) == 10
        assert len(vis_config.users) == 20
        assert len(vis_config.owner) == 30
        assert len(vis_config.admin) == 50
