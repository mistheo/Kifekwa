"""
Unit tests for @field_visibility decorator strict mode validation.

Tests strict mode validation including duplicate field detection and
non-existent field detection with clear error messages.
"""

from __future__ import annotations

import pytest
from pydantic import BaseModel, EmailStr

from app.core.decorators import crud_model, field_visibility
from app.core.registry import ModelRegistry


# Test models with proper field definitions
class BaseUser(BaseModel):
    """Test user model with field annotations."""

    id: str
    username: str
    email: EmailStr
    phone: str
    created_at: str


class BaseProduct(BaseModel):
    """Test product model with field annotations."""

    id: str
    name: str
    price: float
    cost: float
    sku: str


class BaseArticle(BaseModel):
    """Test article model with field annotations."""

    id: str
    title: str
    content: str
    premium_content: str | None = None
    vip_notes: str | None = None


@pytest.fixture
def registry() -> ModelRegistry:
    """Create a fresh ModelRegistry instance for each test."""
    from app.utils.singleton import SingletonMeta

    SingletonMeta.clear_instance(ModelRegistry)
    return ModelRegistry()


@pytest.mark.unit
class TestStrictModeDuplicateValidation:
    """Tests for strict mode duplicate field validation."""

    def test_strict_duplicate_in_public_level(self, registry: ModelRegistry) -> None:
        """Test that duplicates in public level raise error in strict mode."""
        with pytest.raises(
            ValueError,
            match=r"Duplicate fields.*public.*Product",
        ):

            @crud_model(table_name="products")
            @field_visibility(
                public=["id", "name", "id"],  # Duplicate 'id'
                strict=True,
            )
            class Product(BaseProduct):
                pass

    def test_strict_duplicate_in_users_level(self, registry: ModelRegistry) -> None:
        """Test that duplicates in users level raise error in strict mode."""
        with pytest.raises(
            ValueError,
            match=r"Duplicate fields.*users.*User",
        ):

            @crud_model(table_name="users")
            @field_visibility(
                users=["id", "email", "username", "email"],  # Duplicate 'email'
                strict=True,
            )
            class User(BaseUser):
                pass

    def test_strict_duplicate_in_owner_level(self, registry: ModelRegistry) -> None:
        """Test that duplicates in owner level raise error in strict mode."""
        with pytest.raises(
            ValueError,
            match=r"Duplicate fields.*owner.*User",
        ):

            @crud_model(table_name="users")
            @field_visibility(
                owner=["id", "email", "phone", "phone"],  # Duplicate 'phone'
                strict=True,
            )
            class User(BaseUser):
                pass

    def test_strict_duplicate_in_admin_level(self, registry: ModelRegistry) -> None:
        """Test that duplicates in admin level raise error in strict mode."""
        with pytest.raises(
            ValueError,
            match=r"Duplicate fields.*admin.*User",
        ):

            @crud_model(table_name="users")
            @field_visibility(
                admin=["id", "created_at", "email", "created_at"],  # Duplicate
                strict=True,
            )
            class User(BaseUser):
                pass

    def test_strict_duplicate_in_group(self, registry: ModelRegistry) -> None:
        """Test that duplicates in group raise error in strict mode."""
        with pytest.raises(
            ValueError,
            match=r"Duplicate fields.*premium.*Article",
        ):

            @crud_model(table_name="articles")
            @field_visibility(
                public=["id", "title"],
                groups={
                    "premium": ["premium_content", "premium_content"]  # Duplicate
                },
                strict=True,
            )
            class Article(BaseArticle):
                pass

    def test_strict_multiple_duplicates(self, registry: ModelRegistry) -> None:
        """Test error message lists all duplicates."""
        with pytest.raises(
            ValueError,
            match=r"Duplicate fields.*'id', 'name'",  # Both should be mentioned
        ):

            @crud_model(table_name="products")
            @field_visibility(
                public=["id", "name", "price", "id", "name"],  # Multiple duplicates
                strict=True,
            )
            class Product(BaseProduct):
                pass

    def test_non_strict_allows_duplicates(self, registry: ModelRegistry) -> None:
        """Test that non-strict mode allows duplicates."""

        @crud_model(table_name="products")
        @field_visibility(
            public=["id", "name", "id"],  # Duplicate 'id'
            strict=False,  # Explicitly non-strict
        )
        class Product(BaseProduct):
            pass

        # Should not raise error
        assert registry.has_model("Product")


@pytest.mark.unit
class TestStrictModeNonExistentFieldValidation:
    """Tests for strict mode non-existent field validation."""

    def test_strict_invalid_field_in_public(self, registry: ModelRegistry) -> None:
        """Test that non-existent field in public level raises error."""
        with pytest.raises(
            ValueError,
            match=r"Invalid fields.*public.*Product",
        ):

            @crud_model(table_name="products")
            @field_visibility(
                public=["id", "name", "invalid_field"],  # Doesn't exist
                strict=True,
            )
            class Product(BaseProduct):
                pass

    def test_strict_invalid_field_in_users(self, registry: ModelRegistry) -> None:
        """Test that non-existent field in users level raises error."""
        with pytest.raises(
            ValueError,
            match=r"Invalid fields.*users.*User",
        ):

            @crud_model(table_name="users")
            @field_visibility(
                users=["id", "email", "nonexistent"],  # Doesn't exist
                strict=True,
            )
            class User(BaseUser):
                pass

    def test_strict_invalid_field_in_owner(self, registry: ModelRegistry) -> None:
        """Test that non-existent field in owner level raises error."""
        with pytest.raises(
            ValueError,
            match=r"Invalid fields.*owner.*Product",
        ):

            @crud_model(table_name="products")
            @field_visibility(
                owner=["id", "name", "price", "fake_field"],  # Doesn't exist
                strict=True,
            )
            class Product(BaseProduct):
                pass

    def test_strict_invalid_field_in_admin(self, registry: ModelRegistry) -> None:
        """Test that non-existent field in admin level raises error."""
        with pytest.raises(
            ValueError,
            match=r"Invalid fields.*admin.*User",
        ):

            @crud_model(table_name="users")
            @field_visibility(
                admin=["id", "email", "bad_field"],  # Doesn't exist
                strict=True,
            )
            class User(BaseUser):
                pass

    def test_strict_invalid_field_in_group(self, registry: ModelRegistry) -> None:
        """Test that non-existent field in group raises error."""
        with pytest.raises(
            ValueError,
            match=r"Invalid fields.*premium.*Article",
        ):

            @crud_model(table_name="articles")
            @field_visibility(
                public=["id", "title"],
                groups={"premium": ["premium_content", "wrong_field"]},  # Doesn't exist
                strict=True,
            )
            class Article(BaseArticle):
                pass

    def test_strict_error_shows_available_fields(self, registry: ModelRegistry) -> None:
        """Test that error message shows available fields."""
        with pytest.raises(
            ValueError,
            match=r"Available fields:.*'cost'.*'id'.*'name'.*'price'.*'sku'",
        ):

            @crud_model(table_name="products")
            @field_visibility(
                public=["id", "name", "invalid"],
                strict=True,
            )
            class Product(BaseProduct):
                pass

    def test_strict_multiple_invalid_fields(self, registry: ModelRegistry) -> None:
        """Test error message lists all invalid fields."""
        with pytest.raises(
            ValueError,
            match=r"Invalid fields.*'bad1', 'bad2'",  # Both should be mentioned
        ):

            @crud_model(table_name="products")
            @field_visibility(
                public=["id", "bad1", "name", "bad2"],  # Multiple invalid
                strict=True,
            )
            class Product(BaseProduct):
                pass

    def test_non_strict_allows_invalid_fields(self, registry: ModelRegistry) -> None:
        """Test that non-strict mode allows invalid field names."""

        @crud_model(table_name="products")
        @field_visibility(
            public=["id", "name", "nonexistent_field"],  # Doesn't exist
            strict=False,  # Non-strict
        )
        class Product(BaseProduct):
            pass

        # Should not raise error in non-strict mode
        assert registry.has_model("Product")


@pytest.mark.unit
class TestStrictModeErrorMessages:
    """Tests for strict mode error message quality."""

    def test_error_includes_model_name(self, registry: ModelRegistry) -> None:
        """Test that error messages include the model name."""
        with pytest.raises(ValueError, match=r"Product"):

            @crud_model(table_name="products")
            @field_visibility(
                public=["id", "invalid_field"],
                strict=True,
            )
            class Product(BaseProduct):
                pass

    def test_error_includes_level_name(self, registry: ModelRegistry) -> None:
        """Test that error messages include the visibility level name."""
        with pytest.raises(ValueError, match=r"'users' visibility level"):

            @crud_model(table_name="users")
            @field_visibility(
                users=["id", "invalid"],
                strict=True,
            )
            class User(BaseUser):
                pass

    def test_error_includes_field_names(self, registry: ModelRegistry) -> None:
        """Test that error messages include the problematic field names."""
        with pytest.raises(ValueError, match=r"'wrong_field'"):

            @crud_model(table_name="products")
            @field_visibility(
                public=["id", "wrong_field"],
                strict=True,
            )
            class Product(BaseProduct):
                pass

    def test_error_message_clear_for_duplicates(self, registry: ModelRegistry) -> None:
        """Test duplicate error message is clear and actionable."""
        with pytest.raises(
            ValueError,
            match=r"Duplicate fields.*Each field should only be listed once per level",
        ):

            @crud_model(table_name="products")
            @field_visibility(
                public=["id", "name", "id"],
                strict=True,
            )
            class Product(BaseProduct):
                pass

    def test_error_message_clear_for_nonexistent(self, registry: ModelRegistry) -> None:
        """Test non-existent field error message is clear and actionable."""
        with pytest.raises(
            ValueError,
            match=r"These fields do not exist[\s\S]*Available fields:",
        ):

            @crud_model(table_name="products")
            @field_visibility(
                public=["id", "invalid"],
                strict=True,
            )
            class Product(BaseProduct):
                pass


@pytest.mark.unit
class TestStrictModeValidModel:
    """Tests for valid models in strict mode."""

    def test_strict_valid_single_level(self, registry: ModelRegistry) -> None:
        """Test that valid config with single level passes strict mode."""

        @crud_model(table_name="products")
        @field_visibility(
            public=["id", "name", "price"],  # All valid, no duplicates
            strict=True,
        )
        class Product(BaseProduct):
            pass

        assert registry.has_model("Product")
        config = registry.get_model_config("Product")
        assert config is not None
        assert config.field_visibility["strict"] is True

    def test_strict_valid_multiple_levels(self, registry: ModelRegistry) -> None:
        """Test that valid config with multiple levels passes strict mode."""

        @crud_model(table_name="users")
        @field_visibility(
            public=["id", "username"],
            users=["id", "username", "email"],
            owner=["id", "username", "email", "phone"],
            admin=["id", "username", "email", "phone", "created_at"],
            strict=True,
        )
        class User(BaseUser):
            pass

        assert registry.has_model("User")
        config = registry.get_model_config("User")
        assert config is not None
        assert config.field_visibility["strict"] is True

    def test_strict_valid_with_groups(self, registry: ModelRegistry) -> None:
        """Test that valid config with groups passes strict mode."""

        @crud_model(table_name="articles")
        @field_visibility(
            public=["id", "title"],
            users=["id", "title", "content"],
            groups={
                "premium": ["premium_content"],
                "vip": ["vip_notes"],
            },
            strict=True,
        )
        class Article(BaseArticle):
            pass

        assert registry.has_model("Article")
        config = registry.get_model_config("Article")
        assert config is not None
        assert config.field_visibility["strict"] is True

    def test_strict_empty_levels_allowed(self, registry: ModelRegistry) -> None:
        """Test that empty visibility levels are allowed in strict mode."""

        @crud_model(table_name="products")
        @field_visibility(
            public=[],  # Empty is fine
            users=["id", "name"],
            strict=True,
        )
        class Product(BaseProduct):
            pass

        assert registry.has_model("Product")

    def test_strict_subset_of_fields(self, registry: ModelRegistry) -> None:
        """Test that using only a subset of fields works in strict mode."""

        @crud_model(table_name="users")
        @field_visibility(
            public=["id"],  # Only 1 of 5 fields
            strict=True,
        )
        class User(BaseUser):
            pass

        assert registry.has_model("User")

    def test_strict_all_fields(self, registry: ModelRegistry) -> None:
        """Test that using all model fields works in strict mode."""

        @crud_model(table_name="products")
        @field_visibility(
            admin=["id", "name", "price", "cost", "sku"],  # All 5 fields
            strict=True,
        )
        class Product(BaseProduct):
            pass

        assert registry.has_model("Product")
