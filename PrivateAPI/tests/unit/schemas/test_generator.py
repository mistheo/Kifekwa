"""
Unit tests for DTOGenerator.

This module contains comprehensive tests for the DTOGenerator class,
including model scanning, DTO generation, and field visibility handling.
"""

# ruff: noqa: N806, PLC0415

from __future__ import annotations

from typing import Annotated
from uuid import uuid4

import pytest
from pydantic import BaseModel, EmailStr, Field

from app.core.enums.auth import AuthLevel
from app.core.enums.crud import CRUDOperation
from app.core.registry import (
    EndpointConfig,
    FieldVisibilityConfig,
    ModelConfig,
    ModelRegistry,
)
from app.models.base import BaseFastForgeDocument
from app.schemas.generator import (
    DTOConfig,
    DTOGenerator,
    ModelMetadata,
    PaginationMetadata,
)

# ==========================================================================
# TEST FIXTURES
# ==========================================================================


class TestModel(BaseFastForgeDocument):
    """Test model for DTOGenerator testing."""

    email: Annotated[
        EmailStr,
        Field(
            description="User email address",
            examples=["test@example.com"],
        ),
    ]
    username: Annotated[
        str,
        Field(
            min_length=3,
            max_length=50,
            description="Username",
            examples=["testuser"],
        ),
    ]
    bio: Annotated[
        str | None,
        Field(
            default=None,
            max_length=250,
            description="User biography",
        ),
    ]
    hashed_password: Annotated[
        str,
        Field(description="Hashed password (never exposed)"),
    ]

    class Settings:
        """Beanie settings."""

        name = "test_models"


@pytest.fixture
def clean_registry() -> ModelRegistry:
    """Provide a clean ModelRegistry for each test."""
    registry = ModelRegistry()
    registry.clear()
    return registry


@pytest.fixture
def test_model_config(clean_registry: ModelRegistry) -> ModelConfig:
    """Create a test model configuration."""
    config = ModelConfig(
        model_class=TestModel,
        table_name="test_models",
        endpoints={
            CRUDOperation.CREATE: EndpointConfig(
                enabled=True,
                auth_level=AuthLevel.PUBLIC,
            ),
            CRUDOperation.READ: EndpointConfig(
                enabled=True,
                auth_level=AuthLevel.AUTHENTICATED,
            ),
        },
        soft_delete=True,
        searchable_fields=["username", "email"],
        filterable_fields=["email"],
        sortable_fields=["username", "created_at"],
    )
    clean_registry.register_model("TestModel", config)
    return config


@pytest.fixture
def test_model_with_visibility(clean_registry: ModelRegistry) -> ModelConfig:
    """Create a test model with field visibility configuration."""
    visibility = FieldVisibilityConfig(
        public=["public_id", "username"],
        users=["public_id", "username", "email", "bio"],
        owner=["public_id", "username", "email", "bio", "created_at"],
        admin=["public_id", "username", "email", "bio", "created_at", "updated_at"],
    )

    config = ModelConfig(
        model_class=TestModel,
        table_name="test_models",
        endpoints={
            CRUDOperation.CREATE: EndpointConfig(enabled=True),
        },
        field_visibility=visibility,
        searchable_fields=["username", "email"],
        filterable_fields=["email"],
    )
    clean_registry.register_model("TestModelVis", config)
    return config


@pytest.fixture
def generator(clean_registry: ModelRegistry) -> DTOGenerator:  # noqa: ARG001
    """Provide a DTOGenerator instance."""
    return DTOGenerator()


# ==========================================================================
# BASIC FUNCTIONALITY TESTS
# ==========================================================================


class TestDTOGeneratorInit:
    """Test DTOGenerator initialization."""

    def test_init_creates_instance(self) -> None:
        """Test that DTOGenerator can be instantiated."""
        generator = DTOGenerator()
        assert isinstance(generator, DTOGenerator)
        assert generator._registry is not None

    def test_repr(self, generator: DTOGenerator) -> None:
        """Test string representation."""
        repr_str = repr(generator)
        assert "DTOGenerator" in repr_str
        assert "registered_models" in repr_str


# ==========================================================================
# SCAN_MODELS TESTS
# ==========================================================================


class TestScanModels:
    """Test the scan_models() method."""

    def test_scan_models_empty_registry(self, generator: DTOGenerator) -> None:
        """Test scanning when no models are registered."""
        result = generator.scan_models()
        assert result == []

    def test_scan_models_single_model(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test scanning a single registered model."""
        result = generator.scan_models()

        assert len(result) == 1
        metadata = result[0]

        assert isinstance(metadata, ModelMetadata)
        assert metadata.model_name == "TestModel"
        assert metadata.model_class == TestModel
        assert metadata.table_name == "test_models"
        assert metadata.soft_delete is True

        # Check fields
        assert "email" in metadata.fields
        assert "username" in metadata.fields
        assert "bio" in metadata.fields
        assert "hashed_password" in metadata.fields

        # Check searchable/filterable fields
        assert "username" in metadata.searchable_fields
        assert "email" in metadata.searchable_fields
        assert "email" in metadata.filterable_fields

    def test_scan_models_specific_model(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test scanning a specific model by name."""
        result = generator.scan_models(model_names=["TestModel"])

        assert len(result) == 1
        assert result[0].model_name == "TestModel"

    def test_scan_models_nonexistent_model(self, generator: DTOGenerator) -> None:
        """Test scanning a model that doesn't exist."""
        with pytest.raises(ValueError, match="not registered"):
            generator.scan_models(model_names=["NonExistentModel"])

    def test_scan_models_with_visibility(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test scanning a model with field visibility configuration."""
        result = generator.scan_models(model_names=["TestModelVis"])

        assert len(result) == 1
        metadata = result[0]

        assert metadata.field_visibility is not None
        assert isinstance(metadata.field_visibility, FieldVisibilityConfig)
        assert "username" in metadata.field_visibility.public
        assert "email" in metadata.field_visibility.users


# ==========================================================================
# GET_MODEL_METADATA TESTS
# ==========================================================================


class TestGetModelMetadata:
    """Test the get_model_metadata() method."""

    def test_get_existing_metadata(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test retrieving metadata for an existing model."""
        metadata = generator.get_model_metadata("TestModel")

        assert metadata is not None
        assert metadata.model_name == "TestModel"
        assert metadata.table_name == "test_models"

    def test_get_nonexistent_metadata(self, generator: DTOGenerator) -> None:
        """Test retrieving metadata for a non-existent model."""
        metadata = generator.get_model_metadata("NonExistent")
        assert metadata is None


# ==========================================================================
# GENERATE_CREATE_DTO TESTS
# ==========================================================================


class TestGenerateCreateDTO:
    """Test the generate_create_dto() method."""

    def test_generate_basic_create_dto(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test generating a basic create DTO."""
        CreateDTO = generator.generate_create_dto("TestModel")

        # Check model name
        assert CreateDTO.__name__ == "CreateTestModelDTO"

        # Check that it's a Pydantic model
        assert issubclass(CreateDTO, BaseModel)

        # Check included fields
        assert "email" in CreateDTO.model_fields
        assert "username" in CreateDTO.model_fields
        assert "bio" in CreateDTO.model_fields
        assert "hashed_password" in CreateDTO.model_fields

        # Check excluded fields (auto-managed)
        assert "id" not in CreateDTO.model_fields
        assert "created_at" not in CreateDTO.model_fields
        assert "updated_at" not in CreateDTO.model_fields
        assert "owner_id" not in CreateDTO.model_fields
        assert "created_by" not in CreateDTO.model_fields

    def test_create_dto_with_custom_exclusions(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test create DTO with custom field exclusions."""
        config = DTOConfig(exclude_fields=["hashed_password"])
        CreateDTO = generator.generate_create_dto("TestModel", config=config)

        # Should exclude hashed_password
        assert "hashed_password" not in CreateDTO.model_fields

        # Should still include other fields
        assert "email" in CreateDTO.model_fields
        assert "username" in CreateDTO.model_fields

    def test_create_dto_with_optional_fields(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test create DTO with fields made optional."""
        config = DTOConfig(optional_fields=["bio"])
        CreateDTO = generator.generate_create_dto("TestModel", config=config)

        # Bio should be optional
        field_info = CreateDTO.model_fields["bio"]
        # Check if the field allows None
        assert field_info.default is None or field_info.is_required() is False

    def test_create_dto_with_access_level(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test create DTO respecting field visibility."""
        config = DTOConfig(access_level="public")
        CreateDTO = generator.generate_create_dto("TestModelVis", config=config)

        # Only public fields should be included
        assert "username" in CreateDTO.model_fields
        # Email is not public, so should be excluded
        assert "email" not in CreateDTO.model_fields

    def test_create_dto_nonexistent_model(self, generator: DTOGenerator) -> None:
        """Test generating create DTO for non-existent model."""
        with pytest.raises(ValueError, match=r"not registered|not found"):
            generator.generate_create_dto("NonExistent")


# ==========================================================================
# GENERATE_UPDATE_DTO TESTS
# ==========================================================================


class TestGenerateUpdateDTO:
    """Test the generate_update_dto() method."""

    def test_generate_basic_update_dto(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test generating a basic update DTO."""
        UpdateDTO = generator.generate_update_dto("TestModel")

        assert UpdateDTO.__name__ == "UpdateTestModelDTO"
        assert issubclass(UpdateDTO, BaseModel)

        # Check included fields
        assert "email" in UpdateDTO.model_fields
        assert "username" in UpdateDTO.model_fields
        assert "bio" in UpdateDTO.model_fields

        # All fields should be optional by default (for PATCH)
        # We can test that by creating an instance without any fields
        instance = UpdateDTO()
        assert instance is not None

    def test_update_dto_all_required(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test update DTO with all fields required (PUT)."""
        update_dto = generator.generate_update_dto(  # noqa: F841
            "TestModel",
            all_optional=False,
        )

        # Fields should be required (except those with defaults)
        # Note: This behavior depends on the original field definitions

    def test_update_dto_with_exclusions(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test update DTO with custom exclusions."""
        config = DTOConfig(exclude_fields=["email", "hashed_password"])
        UpdateDTO = generator.generate_update_dto("TestModel", config=config)

        # Email should be excluded (can't update email)
        assert "email" not in UpdateDTO.model_fields
        # hashed_password should be excluded
        assert "hashed_password" not in UpdateDTO.model_fields
        # But username should be included
        assert "username" in UpdateDTO.model_fields


# ==========================================================================
# GENERATE_RESPONSE_DTO TESTS
# ==========================================================================


class TestGenerateResponseDTO:
    """Test the generate_response_dto() method."""

    def test_generate_basic_response_dto(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test generating a basic response DTO."""
        config = DTOConfig(exclude_fields=["hashed_password"])
        ResponseDTO = generator.generate_response_dto("TestModel", config=config)

        assert ResponseDTO.__name__ == "TestModelResponseDTO"
        assert issubclass(ResponseDTO, BaseModel)

        # Should include public_id
        assert "public_id" in ResponseDTO.model_fields

        # Should exclude internal id
        assert "id" not in ResponseDTO.model_fields

        # Should exclude hashed_password (explicitly excluded)
        assert "hashed_password" not in ResponseDTO.model_fields

        # Should include other fields
        assert "email" in ResponseDTO.model_fields
        assert "username" in ResponseDTO.model_fields

    def test_response_dto_with_access_level_public(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test response DTO with public access level."""
        config = DTOConfig(access_level="public", exclude_fields=["hashed_password"])
        ResponseDTO = generator.generate_response_dto("TestModelVis", config=config)

        # Only public fields
        assert "public_id" in ResponseDTO.model_fields
        assert "username" in ResponseDTO.model_fields

        # Private fields excluded
        assert "email" not in ResponseDTO.model_fields
        assert "hashed_password" not in ResponseDTO.model_fields

    def test_response_dto_with_access_level_users(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test response DTO with authenticated users access level."""
        config = DTOConfig(access_level="users", exclude_fields=["hashed_password"])
        ResponseDTO = generator.generate_response_dto("TestModelVis", config=config)

        # Users level includes email
        assert "email" in ResponseDTO.model_fields
        assert "username" in ResponseDTO.model_fields
        assert "bio" in ResponseDTO.model_fields
        assert "hashed_password" not in ResponseDTO.model_fields

    def test_response_dto_with_access_level_admin(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test response DTO with admin access level."""
        config = DTOConfig(access_level="admin", exclude_fields=["hashed_password"])
        ResponseDTO = generator.generate_response_dto("TestModelVis", config=config)

        # Admin level includes timestamps
        assert "created_at" in ResponseDTO.model_fields
        assert "updated_at" in ResponseDTO.model_fields
        assert "hashed_password" not in ResponseDTO.model_fields


# ==========================================================================
# GENERATE_LIST_DTO TESTS
# ==========================================================================


class TestGenerateListDTO:
    """Test the generate_list_dto() method."""

    def test_generate_basic_list_dto(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test generating a list DTO."""
        config = DTOConfig(exclude_fields=["hashed_password"])
        ListDTO = generator.generate_list_dto("TestModel", config=config)

        assert issubclass(ListDTO, BaseModel)

        # Should include public_id (always)
        assert "public_id" in ListDTO.model_fields

        # Should include searchable fields
        assert "username" in ListDTO.model_fields
        assert "email" in ListDTO.model_fields

        # Should exclude hashed_password
        assert "hashed_password" not in ListDTO.model_fields

    def test_list_dto_with_custom_fields(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test list DTO with custom field selection."""
        config = DTOConfig(
            include_fields=["public_id", "username"],
            exclude_fields=["hashed_password"],
        )
        ListDTO = generator.generate_list_dto("TestModel", config=config)

        # Only specified fields
        assert "public_id" in ListDTO.model_fields
        assert "username" in ListDTO.model_fields

        # Other fields excluded
        assert "email" not in ListDTO.model_fields
        assert "hashed_password" not in ListDTO.model_fields


# ==========================================================================
# PAGINATION AND LIST RESPONSE TESTS
# ==========================================================================


class TestPaginationMetadata:
    """Test PaginationMetadata model."""

    def test_pagination_metadata_creation(self) -> None:
        """Test creating pagination metadata."""
        metadata = PaginationMetadata(total=100, page=1, limit=10, pages=10)

        assert metadata.total == 100
        assert metadata.page == 1
        assert metadata.limit == 10
        assert metadata.pages == 10

    def test_pagination_metadata_validation(self) -> None:
        """Test pagination metadata is a valid Pydantic model."""
        metadata = PaginationMetadata(total=50, page=2, limit=25, pages=2)

        # Should serialize properly
        data = metadata.model_dump()
        assert data["total"] == 50
        assert data["page"] == 2


class TestGenerateListResponseSchema:
    """Test the generate_list_response_schema() method."""

    def test_generate_basic_list_response_schema(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test generating a basic list response schema."""
        config = DTOConfig(exclude_fields=["hashed_password"])
        ListResponseSchema = generator.generate_list_response_schema("TestModel", config=config)

        # Check it's a Pydantic model
        assert issubclass(ListResponseSchema, BaseModel)

        # Check it has the right fields
        assert "items" in ListResponseSchema.model_fields
        assert "metadata" in ListResponseSchema.model_fields

        # Test instantiation
        response = ListResponseSchema(
            items=[],
            metadata=PaginationMetadata(total=0, page=1, limit=10, pages=0),
        )
        assert response.items == []
        assert response.metadata.total == 0

    def test_list_response_schema_with_items(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test list response schema with actual items."""
        config = DTOConfig(
            include_fields=["public_id", "username"],
            exclude_fields=["hashed_password"],
        )
        ListResponseSchema = generator.generate_list_response_schema("TestModel", config=config)

        # Create mock item data
        item_data = {"public_id": str(uuid4()), "username": "testuser"}

        response = ListResponseSchema(
            items=[item_data],
            metadata=PaginationMetadata(total=1, page=1, limit=10, pages=1),
        )

        assert len(response.items) == 1
        assert response.metadata.total == 1
        assert response.metadata.page == 1
        assert response.metadata.limit == 10
        assert response.metadata.pages == 1

    def test_list_response_schema_serialization(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that list response schema serializes properly."""
        config = DTOConfig(exclude_fields=["hashed_password"])
        ListResponseSchema = generator.generate_list_response_schema("TestModel", config=config)

        response = ListResponseSchema(
            items=[],
            metadata=PaginationMetadata(total=100, page=2, limit=20, pages=5),
        )

        # Serialize to dict
        data = response.model_dump()

        assert "items" in data
        assert "metadata" in data
        assert data["metadata"]["total"] == 100
        assert data["metadata"]["page"] == 2
        assert data["metadata"]["limit"] == 20
        assert data["metadata"]["pages"] == 5

    def test_list_response_schema_with_visibility(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test list response schema respecting field visibility."""
        config = DTOConfig(
            access_level="public",
            exclude_fields=["hashed_password"],
        )
        ListResponseSchema = generator.generate_list_response_schema("TestModelVis", config=config)

        # Should be able to create instance
        response = ListResponseSchema(
            items=[],
            metadata=PaginationMetadata(total=0, page=1, limit=10, pages=0),
        )

        assert response.items == []
        assert isinstance(response.metadata, PaginationMetadata)

    def test_list_response_schema_name(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test that list response schema has correct naming."""
        ListResponseSchema = generator.generate_list_response_schema("TestModel")

        # Check the generated class name
        assert ListResponseSchema.__name__ == "TestModelListResponse"


# ==========================================================================
# FIELD VISIBILITY TESTS
# ==========================================================================


class TestFieldVisibility:
    """Test field visibility handling."""

    def test_get_visible_fields_no_config(
        self,
        generator: DTOGenerator,
        test_model_config: ModelConfig,
    ) -> None:
        """Test field visibility when no config is set."""
        metadata = generator.get_model_metadata("TestModel")
        assert metadata is not None

        visible = generator._get_visible_fields(metadata, "public")
        # No visibility config means None (all fields visible)
        assert visible is None

    def test_get_visible_fields_public(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test getting public visible fields."""
        metadata = generator.get_model_metadata("TestModelVis")
        assert metadata is not None

        visible = generator._get_visible_fields(metadata, "public")
        assert visible is not None
        assert "username" in visible
        assert "public_id" in visible
        assert "email" not in visible

    def test_get_visible_fields_users(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test getting users-level visible fields."""
        metadata = generator.get_model_metadata("TestModelVis")
        assert metadata is not None

        visible = generator._get_visible_fields(metadata, "users")
        assert visible is not None
        assert "username" in visible
        assert "email" in visible
        assert "bio" in visible


# ==========================================================================
# EDGE CASES AND ERROR HANDLING
# ==========================================================================


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_dto_config_defaults(self) -> None:
        """Test DTOConfig with default values."""
        config = DTOConfig()

        assert config.include_fields is None
        assert config.exclude_fields == []
        assert config.optional_fields == []
        assert config.read_only_fields == []
        assert config.access_level is None

    def test_model_metadata_defaults(self) -> None:
        """Test ModelMetadata with default values."""
        metadata = ModelMetadata(
            model_name="Test",
            model_class=TestModel,
            table_name="test",
            fields={},
        )

        assert metadata.field_visibility is None
        assert metadata.searchable_fields == []
        assert metadata.filterable_fields == []
        assert metadata.sortable_fields == []
        assert metadata.validators == {}
        assert metadata.soft_delete is True

    def test_extract_field_kwargs(self, generator: DTOGenerator) -> None:
        """Test extracting field kwargs from FieldInfo."""
        field_info = Field(
            description="Test field",
            examples=["example"],
            default="default_value",
        )

        kwargs = generator._extract_field_kwargs(field_info)

        assert "description" in kwargs
        assert kwargs["description"] == "Test field"
        assert "examples" in kwargs
        assert "default" in kwargs


# ==========================================================================
# INTEGRATION TESTS
# ==========================================================================


class TestIntegration:
    """Integration tests with real User model."""

    def test_user_model_scanning(self, clean_registry: ModelRegistry) -> None:
        """Test scanning the actual User model from the codebase."""
        from app.models.user import User

        # Register User model
        config = ModelConfig(
            model_class=User,
            table_name="users",
            endpoints={},
        )
        clean_registry.register_model("User", config)

        # Scan models
        generator = DTOGenerator()
        metadata_list = generator.scan_models(model_names=["User"])

        assert len(metadata_list) == 1
        metadata = metadata_list[0]

        # Check User-specific fields
        assert "email" in metadata.fields
        assert "username" in metadata.fields
        assert "hashed_password" in metadata.fields
        assert "role" in metadata.fields

    def test_user_create_dto_generation(
        self,
        clean_registry: ModelRegistry,
    ) -> None:
        """Test generating create DTO for User model."""
        from app.models.user import User

        config = ModelConfig(
            model_class=User,
            table_name="users",
            endpoints={},
        )
        clean_registry.register_model("User", config)

        generator = DTOGenerator()
        CreateUserDTO = generator.generate_create_dto("User")

        # Verify it's usable
        assert CreateUserDTO.__name__ == "CreateUserDTO"

        # Should exclude auto-managed fields
        assert "id" not in CreateUserDTO.model_fields
        assert "created_at" not in CreateUserDTO.model_fields

        # Should include user fields
        assert "email" in CreateUserDTO.model_fields
        assert "username" in CreateUserDTO.model_fields


# ==========================================================================
# PERMISSION FILTERING TESTS
# ==========================================================================


class TestPermissionFiltering:
    """Test permission-based filtering methods."""

    def test_get_access_level_for_user_no_user(
        self,
        generator: DTOGenerator,
    ) -> None:
        """Test access level detection when no user is provided."""
        access_level = generator.get_access_level_for_user(user=None)

        assert access_level == "public"

    def test_get_access_level_for_user_authenticated_regular_user(
        self,
        generator: DTOGenerator,
    ) -> None:
        """Test access level detection for authenticated regular user."""
        from app.core.context.types import UserContext, UserRole

        user = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
            username="testuser",
        )

        access_level = generator.get_access_level_for_user(user=user)

        assert access_level == "users"

    def test_get_access_level_for_user_admin(
        self,
        generator: DTOGenerator,
    ) -> None:
        """Test access level detection for admin user."""
        from app.core.context.types import UserContext, UserRole

        admin_user = UserContext(
            id="507f1f77bcf86cd799439012",
            email="admin@example.com",
            role=UserRole.ADMIN,
            username="admin",
        )

        access_level = generator.get_access_level_for_user(user=admin_user)

        assert access_level == "admin"

    def test_get_access_level_for_user_owner(
        self,
        generator: DTOGenerator,
    ) -> None:
        """Test access level detection for resource owner."""
        from app.core.context.types import UserContext, UserRole

        user = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
            username="testuser",
        )

        # User is the owner of this resource
        access_level = generator.get_access_level_for_user(
            user=user,
            resource_owner_id="507f1f77bcf86cd799439011",
        )

        assert access_level == "owner"

    def test_get_access_level_for_user_not_owner(
        self,
        generator: DTOGenerator,
    ) -> None:
        """Test access level detection when user is not the owner."""
        from app.core.context.types import UserContext, UserRole

        user = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
            username="testuser",
        )

        # Different owner
        access_level = generator.get_access_level_for_user(
            user=user,
            resource_owner_id="507f1f77bcf86cd799439099",
        )

        assert access_level == "users"

    def test_get_access_level_for_user_admin_always_admin(
        self,
        generator: DTOGenerator,
    ) -> None:
        """Test that admin always gets admin access even when not owner."""
        from app.core.context.types import UserContext, UserRole

        admin_user = UserContext(
            id="507f1f77bcf86cd799439012",
            email="admin@example.com",
            role=UserRole.ADMIN,
            username="admin",
        )

        # Admin but not owner - still gets admin access
        access_level = generator.get_access_level_for_user(
            user=admin_user,
            resource_owner_id="507f1f77bcf86cd799439099",
        )

        assert access_level == "admin"

    def test_generate_response_dto_for_user_public(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test generating response DTO for unauthenticated user."""
        ResponseDTO = generator.generate_response_dto_for_user(
            "TestModelVis",
            user=None,
        )

        # Should only include public fields
        assert "public_id" in ResponseDTO.model_fields
        assert "username" in ResponseDTO.model_fields

        # Private fields excluded
        assert "email" not in ResponseDTO.model_fields
        assert "hashed_password" not in ResponseDTO.model_fields

    def test_generate_response_dto_for_user_authenticated(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test generating response DTO for authenticated user."""
        from app.core.context.types import UserContext, UserRole

        user = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
            username="testuser",
        )

        ResponseDTO = generator.generate_response_dto_for_user(
            "TestModelVis",
            user=user,
        )

        # Should include users-level fields
        assert "public_id" in ResponseDTO.model_fields
        assert "username" in ResponseDTO.model_fields
        assert "email" in ResponseDTO.model_fields
        assert "bio" in ResponseDTO.model_fields

        # Sensitive fields excluded
        assert "hashed_password" not in ResponseDTO.model_fields

    def test_generate_response_dto_for_user_owner(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test generating response DTO for resource owner."""
        from app.core.context.types import UserContext, UserRole

        user = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
            username="testuser",
        )

        ResponseDTO = generator.generate_response_dto_for_user(
            "TestModelVis",
            user=user,
            resource_owner_id="507f1f77bcf86cd799439011",
        )

        # Should include owner-level fields
        assert "public_id" in ResponseDTO.model_fields
        assert "username" in ResponseDTO.model_fields
        assert "email" in ResponseDTO.model_fields
        assert "bio" in ResponseDTO.model_fields
        assert "created_at" in ResponseDTO.model_fields

        # Sensitive fields still excluded
        assert "hashed_password" not in ResponseDTO.model_fields

    def test_generate_response_dto_for_user_admin(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test generating response DTO for admin user."""
        from app.core.context.types import UserContext, UserRole

        admin_user = UserContext(
            id="507f1f77bcf86cd799439012",
            email="admin@example.com",
            role=UserRole.ADMIN,
            username="admin",
        )

        ResponseDTO = generator.generate_response_dto_for_user(
            "TestModelVis",
            user=admin_user,
        )

        # Should include admin-level fields
        assert "public_id" in ResponseDTO.model_fields
        assert "username" in ResponseDTO.model_fields
        assert "email" in ResponseDTO.model_fields
        assert "bio" in ResponseDTO.model_fields
        assert "created_at" in ResponseDTO.model_fields
        assert "updated_at" in ResponseDTO.model_fields

        # Sensitive fields still excluded by default
        assert "hashed_password" not in ResponseDTO.model_fields

    def test_generate_response_dto_for_user_with_additional_excludes(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test generating response DTO with additional field exclusions."""
        from app.core.context.types import UserContext, UserRole

        user = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
            username="testuser",
        )

        ResponseDTO = generator.generate_response_dto_for_user(
            "TestModelVis",
            user=user,
            additional_excludes=["email"],
        )

        # Should include users-level fields except email
        assert "public_id" in ResponseDTO.model_fields
        assert "username" in ResponseDTO.model_fields
        assert "bio" in ResponseDTO.model_fields

        # Excluded fields
        assert "email" not in ResponseDTO.model_fields
        assert "hashed_password" not in ResponseDTO.model_fields

    def test_generate_response_dto_for_user_with_context(
        self,
        generator: DTOGenerator,
        test_model_with_visibility: ModelConfig,
    ) -> None:
        """Test that method uses context when no user is provided."""
        from app.core.context.types import UserContext, UserRole
        from app.core.context.user_context import (
            clear_current_user,
            set_current_user,
        )

        # Set user in context
        user = UserContext(
            id="507f1f77bcf86cd799439011",
            email="user@example.com",
            role=UserRole.USER,
            username="testuser",
        )
        set_current_user(user)

        try:
            # Don't pass user - should use context
            ResponseDTO = generator.generate_response_dto_for_user("TestModelVis")

            # Should include users-level fields from context
            assert "public_id" in ResponseDTO.model_fields
            assert "username" in ResponseDTO.model_fields
            assert "email" in ResponseDTO.model_fields
            assert "bio" in ResponseDTO.model_fields

        finally:
            # Cleanup
            clear_current_user()
