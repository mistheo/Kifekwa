"""
Unit tests for validation decorators (@validate_with_pydantic and @custom_validator).

Tests decorator functionality, validator registration, error handling, and integration
with the ModelRegistry.
"""

from __future__ import annotations

from typing import Any

import pytest
from pydantic import BaseModel, EmailStr, Field, ValidationError

from app.core.decorators import crud_model, custom_validator, validate_with_pydantic
from app.core.registry import ModelRegistry


# Test Pydantic schemas
class UserCreateSchema(BaseModel):
    """Pydantic schema for user creation validation."""

    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    age: int = Field(ge=18, le=120)


class ProductSchema(BaseModel):
    """Pydantic schema for product validation."""

    name: str = Field(min_length=1, max_length=100)
    price: float = Field(gt=0)
    stock: int = Field(ge=0)


# Test model base classes
class BaseUser:
    """Base user model for testing."""

    username: str
    email: str
    age: int


class BaseProduct:
    """Base product model for testing."""

    name: str
    price: float
    stock: int


class BaseArticle:
    """Base article model for testing."""

    title: str
    content: str
    views: int


@pytest.fixture
def registry() -> ModelRegistry:
    """Create a fresh ModelRegistry instance for each test."""
    from app.utils.singleton import SingletonMeta

    SingletonMeta.clear_instance(ModelRegistry)
    return ModelRegistry()


@pytest.mark.unit
class TestValidateWithPydantic:
    """Tests for @validate_with_pydantic decorator."""

    def test_validate_with_pydantic_basic(self, registry: ModelRegistry) -> None:
        """Test basic Pydantic validation decorator."""

        @crud_model(table_name="users")
        @validate_with_pydantic(UserCreateSchema)
        class User(BaseUser):
            pass

        # Check model is registered
        assert registry.has_model("User")

        # Check validator is registered
        config = registry.get_model_config("User")
        assert config is not None
        assert "__pydantic_schema__" in config.validators
        assert len(config.validators["__pydantic_schema__"]) == 1

    def test_validate_with_pydantic_validates_data(self, registry: ModelRegistry) -> None:
        """Test that Pydantic validator actually validates data."""

        @crud_model(table_name="users")
        @validate_with_pydantic(UserCreateSchema)
        class User(BaseUser):
            pass

        config = registry.get_model_config("User")
        assert config is not None

        validator_func = config.validators["__pydantic_schema__"][0]

        # Valid data should pass
        valid_data = {"username": "john_doe", "email": "john@example.com", "age": 25}
        result = validator_func(valid_data)
        assert result == valid_data

        # Invalid data should raise ValidationError
        invalid_data = {
            "username": "ab",
            "email": "invalid",
            "age": 15,
        }  # Too short, invalid email, too young
        with pytest.raises(ValidationError):
            validator_func(invalid_data)

    def test_validate_with_pydantic_applies_defaults(self, registry: ModelRegistry) -> None:
        """Test that Pydantic validator applies default values."""

        class SchemaWithDefaults(BaseModel):
            name: str
            is_active: bool = True
            count: int = 0

        @crud_model(table_name="items")
        @validate_with_pydantic(SchemaWithDefaults)
        class Item:
            name: str
            is_active: bool
            count: int

        config = registry.get_model_config("Item")
        assert config is not None

        validator_func = config.validators["__pydantic_schema__"][0]

        # Data without defaults
        data = {"name": "test"}
        result = validator_func(data)

        # Defaults should be applied
        assert result["name"] == "test"
        assert result["is_active"] is True
        assert result["count"] == 0

    def test_validate_with_pydantic_non_basemodel_raises_error(
        self, registry: ModelRegistry
    ) -> None:
        """Test that non-BaseModel schema raises TypeError."""

        class NotASchema:
            pass

        with pytest.raises(TypeError, match="must be a Pydantic BaseModel subclass"):

            @crud_model(table_name="users")
            @validate_with_pydantic(NotASchema)  # type: ignore[arg-type]
            class User(BaseUser):
                pass

    def test_validate_with_pydantic_decorator_order(self, registry: ModelRegistry) -> None:
        """Test that decorator works when applied before @crud_model."""

        @validate_with_pydantic(UserCreateSchema)
        @crud_model(table_name="users")
        class User(BaseUser):
            pass

        # Should still work - validator picked up from class attribute
        config = registry.get_model_config("User")
        assert config is not None
        assert "__pydantic_schema__" in config.validators

    def test_validate_with_pydantic_multiple_models(self, registry: ModelRegistry) -> None:
        """Test multiple models with different schemas."""

        @crud_model(table_name="users")
        @validate_with_pydantic(UserCreateSchema)
        class User(BaseUser):
            pass

        @crud_model(table_name="products")
        @validate_with_pydantic(ProductSchema)
        class Product(BaseProduct):
            pass

        # Both should be registered with their own validators
        user_config = registry.get_model_config("User")
        product_config = registry.get_model_config("Product")

        assert user_config is not None
        assert product_config is not None

        assert "__pydantic_schema__" in user_config.validators
        assert "__pydantic_schema__" in product_config.validators

        # Validators should be different
        assert (
            user_config.validators["__pydantic_schema__"][0]
            != product_config.validators["__pydantic_schema__"][0]
        )


@pytest.mark.unit
class TestCustomValidator:
    """Tests for @custom_validator decorator."""

    def test_custom_validator_basic(self, registry: ModelRegistry) -> None:
        """Test basic custom validator with field parameter."""

        def validate_age(value: int) -> int:
            if value < 18 or value > 120:
                raise ValueError("Age must be between 18 and 120")
            return value

        @crud_model(table_name="users")
        @custom_validator(field="age", validator_func=validate_age)
        class User(BaseUser):
            pass

        # Check validator is registered
        config = registry.get_model_config("User")
        assert config is not None
        assert "age" in config.validators
        assert len(config.validators["age"]) == 1
        assert config.validators["age"][0] == validate_age

    def test_custom_validator_validates_data(self, registry: ModelRegistry) -> None:
        """Test that custom validator actually validates data."""

        def validate_price(value: float) -> float:
            if value <= 0:
                raise ValueError("Price must be positive")
            return value

        @crud_model(table_name="products")
        @custom_validator(field="price", validator_func=validate_price)
        class Product(BaseProduct):
            pass

        config = registry.get_model_config("Product")
        assert config is not None

        validator_func = config.validators["price"][0]

        # Valid price should pass
        assert validator_func(99.99) == 99.99

        # Invalid price should raise ValueError
        with pytest.raises(ValueError, match="Price must be positive"):
            validator_func(-10.0)

    def test_custom_validator_multiple_validators_same_field(self, registry: ModelRegistry) -> None:
        """Test multiple validators on the same field."""

        def validate_min_length(value: str) -> str:
            if len(value) < 3:
                raise ValueError("Must be at least 3 characters")
            return value

        def validate_no_spaces(value: str) -> str:
            if " " in value:
                raise ValueError("Cannot contain spaces")
            return value

        @crud_model(table_name="users")
        @custom_validator(field="username", validator_func=validate_min_length)
        @custom_validator(field="username", validator_func=validate_no_spaces)
        class User(BaseUser):
            pass

        config = registry.get_model_config("User")
        assert config is not None
        assert "username" in config.validators
        assert len(config.validators["username"]) == 2

    def test_custom_validator_without_field_for_model_data(self, registry: ModelRegistry) -> None:
        """Test custom validator without field parameter for entire model data."""

        def validate_user_data(data: dict[str, Any]) -> dict[str, Any]:
            if data.get("age", 0) < 18 and not data.get("parent_consent", False):
                raise ValueError("Users under 18 need parent consent")
            return data

        @crud_model(table_name="users")
        @custom_validator(validator_func=validate_user_data)
        class User(BaseUser):
            pass

        config = registry.get_model_config("User")
        assert config is not None
        assert "__model_data__" in config.validators
        assert len(config.validators["__model_data__"]) == 1

        # Test the validator
        validator_func = config.validators["__model_data__"][0]

        # Valid: adult user
        assert validator_func({"age": 25, "username": "test", "email": "test@example.com"})

        # Valid: minor with consent
        assert validator_func(
            {"age": 16, "parent_consent": True, "username": "test", "email": "test@example.com"}
        )

        # Invalid: minor without consent
        with pytest.raises(ValueError, match="Users under 18 need parent consent"):
            validator_func({"age": 16, "username": "test", "email": "test@example.com"})

    def test_custom_validator_decorator_order(self, registry: ModelRegistry) -> None:
        """Test that decorator works when applied before @crud_model."""

        def validate_stock(value: int) -> int:
            if value < 0:
                raise ValueError("Stock cannot be negative")
            return value

        @custom_validator(field="stock", validator_func=validate_stock)
        @crud_model(table_name="products")
        class Product(BaseProduct):
            pass

        # Should still work - validator picked up from class attribute
        config = registry.get_model_config("Product")
        assert config is not None
        assert "stock" in config.validators

    def test_custom_validator_non_callable_raises_error(self, registry: ModelRegistry) -> None:
        """Test that non-callable validator raises TypeError."""
        not_a_function = "I am not callable"

        with pytest.raises(TypeError, match="must be callable"):

            @crud_model(table_name="users")
            @custom_validator(field="age", validator_func=not_a_function)  # type: ignore[arg-type]
            class User(BaseUser):
                pass

    def test_custom_validator_multiple_fields(self, registry: ModelRegistry) -> None:
        """Test validators on multiple different fields."""

        def validate_title(value: str) -> str:
            if len(value) < 5:
                raise ValueError("Title too short")
            return value

        def validate_views(value: int) -> int:
            if value < 0:
                raise ValueError("Views cannot be negative")
            return value

        @crud_model(table_name="articles")
        @custom_validator(field="title", validator_func=validate_title)
        @custom_validator(field="views", validator_func=validate_views)
        class Article(BaseArticle):
            pass

        config = registry.get_model_config("Article")
        assert config is not None

        # Both fields should have validators
        assert "title" in config.validators
        assert "views" in config.validators
        assert len(config.validators["title"]) == 1
        assert len(config.validators["views"]) == 1


@pytest.mark.unit
class TestValidatorIntegration:
    """Tests for integration between different validator decorators."""

    def test_pydantic_and_custom_validators_together(self, registry: ModelRegistry) -> None:
        """Test using both Pydantic and custom validators on same model."""

        def validate_username_custom(value: str) -> str:
            if value.lower() == "admin":
                raise ValueError("Username 'admin' is reserved")
            return value

        @crud_model(table_name="users")
        @validate_with_pydantic(UserCreateSchema)
        @custom_validator(field="username", validator_func=validate_username_custom)
        class User(BaseUser):
            pass

        config = registry.get_model_config("User")
        assert config is not None

        # Both should be registered
        assert "__pydantic_schema__" in config.validators
        assert "username" in config.validators

    def test_validators_with_crud_model_parameter(self, registry: ModelRegistry) -> None:
        """Test that decorators merge with validators parameter in @crud_model."""

        def validate_age_decorator(value: int) -> int:
            if value < 0:
                raise ValueError("Age cannot be negative")
            return value

        def validate_age_parameter(value: int) -> int:
            if value > 150:
                raise ValueError("Age unrealistic")
            return value

        @custom_validator(field="age", validator_func=validate_age_decorator)
        @crud_model(
            table_name="users",
            validators={"age": [validate_age_parameter]},
        )
        class User(BaseUser):
            pass

        config = registry.get_model_config("User")
        assert config is not None

        # Should have both validators merged
        assert "age" in config.validators
        assert len(config.validators["age"]) == 2
        assert validate_age_parameter in config.validators["age"]
        assert validate_age_decorator in config.validators["age"]

    def test_multiple_models_isolated_validators(self, registry: ModelRegistry) -> None:
        """Test that validators are isolated between different models."""

        def validate_user_age(value: int) -> int:
            if value < 18:
                raise ValueError("Must be 18 or older")
            return value

        def validate_product_price(value: float) -> float:
            if value <= 0:
                raise ValueError("Price must be positive")
            return value

        @crud_model(table_name="users")
        @custom_validator(field="age", validator_func=validate_user_age)
        class User(BaseUser):
            pass

        @crud_model(table_name="products")
        @custom_validator(field="price", validator_func=validate_product_price)
        class Product(BaseProduct):
            pass

        user_config = registry.get_model_config("User")
        product_config = registry.get_model_config("Product")

        assert user_config is not None
        assert product_config is not None

        # Each model should have only its own validators
        assert "age" in user_config.validators
        assert "age" not in product_config.validators

        assert "price" in product_config.validators
        assert "price" not in user_config.validators


@pytest.mark.unit
class TestValidatorEdgeCases:
    """Tests for edge cases and error conditions."""

    def test_validator_on_unregistered_model(self, registry: ModelRegistry) -> None:
        """Test validator decorator on model not yet registered."""

        def validate_name(value: str) -> str:
            return value.upper()

        @custom_validator(field="name", validator_func=validate_name)
        class Product(BaseProduct):
            pass

        # Should store validator on class
        assert hasattr(Product, "_validators")
        assert "name" in Product._validators

    def test_empty_validator_list(self, registry: ModelRegistry) -> None:
        """Test model with empty validators parameter."""

        @crud_model(table_name="users", validators={})
        class User(BaseUser):
            pass

        config = registry.get_model_config("User")
        assert config is not None
        assert config.validators == {}

    def test_validator_returns_modified_value(self, registry: ModelRegistry) -> None:
        """Test validator that modifies the value."""

        def normalize_email(value: str) -> str:
            return value.lower().strip()

        @crud_model(table_name="users")
        @custom_validator(field="email", validator_func=normalize_email)
        class User(BaseUser):
            pass

        config = registry.get_model_config("User")
        assert config is not None

        validator_func = config.validators["email"][0]

        # Validator should normalize email
        assert validator_func("  TEST@EXAMPLE.COM  ") == "test@example.com"

    def test_pydantic_validator_with_complex_types(self, registry: ModelRegistry) -> None:
        """Test Pydantic validator with complex field types."""

        class ComplexSchema(BaseModel):
            tags: list[str] = Field(min_length=1)
            metadata: dict[str, Any] = Field(default_factory=dict)
            rating: float = Field(ge=0.0, le=5.0)

        @crud_model(table_name="articles")
        @validate_with_pydantic(ComplexSchema)
        class Article:
            tags: list[str]
            metadata: dict[str, Any]
            rating: float

        config = registry.get_model_config("Article")
        assert config is not None

        validator_func = config.validators["__pydantic_schema__"][0]

        # Valid complex data
        valid_data = {"tags": ["python", "testing"], "metadata": {"author": "John"}, "rating": 4.5}
        result = validator_func(valid_data)
        assert result["tags"] == ["python", "testing"]
        assert result["rating"] == 4.5

        # Invalid: empty tags list
        with pytest.raises(ValidationError):
            validator_func({"tags": [], "rating": 3.0})

        # Invalid: rating out of range
        with pytest.raises(ValidationError):
            validator_func({"tags": ["test"], "rating": 6.0})
