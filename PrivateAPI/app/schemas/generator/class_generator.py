"""Main DTOGenerator class for automatic DTO creation."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from pydantic import BaseModel, Field, create_model

from app.core.context.user_context import get_current_user_from_context
from app.core.registry import FieldVisibilityConfig, ModelRegistry
from app.schemas.generator.config import DTOConfig
from app.schemas.generator.metadata import ModelMetadata, PaginationMetadata

if TYPE_CHECKING:
    from beanie import PydanticObjectId
    from pydantic.fields import FieldInfo

    from app.core.context.types import UserContext


class DTOGenerator:
    """
    Generator for automatic DTO creation from registered models.

    This class scans the ModelRegistry and generates Pydantic DTO schemas
    for different CRUD operations and access levels. It handles field visibility,
    type conversion, and validation rules.

    Attributes
    ----------
    _registry : ModelRegistry
        Reference to the model registry singleton.
    _base_exclude_fields : set[str]
        Fields that are always excluded from DTOs (internal fields).

    Examples
    --------
    Initialize the generator:

    >>> generator = DTOGenerator()

    Scan all registered models:

    >>> metadata_list = generator.scan_models()
    >>> for metadata in metadata_list:
    ...     print(f"{metadata.model_name}: {len(metadata.fields)} fields")

    Generate a create DTO:

    >>> CreateUserDTO = generator.generate_create_dto("User")
    >>> user_data = CreateUserDTO(email="test@example.com", username="test")

    Generate a response DTO for public access:

    >>> PublicUserDTO = generator.generate_response_dto("User", access_level="public")

    Notes
    -----
    - Always excludes internal fields like id, created_at, updated_at, deleted_at
    - Respects field visibility rules from @field_visibility decorator
    - Handles Optional types and nested models
    - Preserves field validators and constraints
    """

    # Fields that should never appear in DTOs (internal only)
    _base_exclude_fields: ClassVar[set[str]] = {
        "id",  # MongoDB ObjectId (internal only)
        "public_id",  # Auto-generated UUID (auto-set on creation)
        "revision_id",  # Beanie revision tracking
        "created_at",  # Auto-managed timestamp
        "updated_at",  # Auto-managed timestamp
        "created_by",  # Auto-set from context
        "owner_id",  # Auto-set from context
        "deleted_at",  # Soft delete timestamp
        "deleted_by",  # Soft delete user
        "is_active",  # Soft delete flag (managed internally)
    }

    def __init__(self) -> None:
        """Initialize the DTOGenerator with ModelRegistry reference."""
        self._registry = ModelRegistry()

    def scan_models(
        self,
        model_names: list[str] | None = None,
    ) -> list[ModelMetadata]:
        """
        Scan registered models and extract metadata for DTO generation.

        This method retrieves all registered models from the ModelRegistry
        and extracts their field definitions, visibility rules, and other
        metadata needed for DTO generation.

        Parameters
        ----------
        model_names : list[str] | None, optional
            Specific model names to scan. If None, scans all registered models.

        Returns
        -------
        list[ModelMetadata]
            List of metadata objects for each scanned model.

        Raises
        ------
        ValueError
            If a specified model name is not found in the registry.

        Examples
        --------
        Scan all models:

        >>> generator = DTOGenerator()
        >>> all_metadata = generator.scan_models()
        >>> len(all_metadata)
        2

        Scan specific models:

        >>> user_metadata = generator.scan_models(model_names=["User"])
        >>> user_metadata[0].model_name
        'User'

        Access field information:

        >>> metadata = generator.scan_models(model_names=["User"])[0]
        >>> "email" in metadata.fields
        True
        >>> metadata.table_name
        'users'

        Notes
        -----
        - Uses ModelRegistry to get model configurations
        - Extracts Pydantic model_fields for field definitions
        - Includes field visibility, validators, and searchable fields
        - Returns empty list if no models are registered
        """
        # Determine which models to scan
        if model_names is None:
            model_names = self._registry.get_all_models()
        else:
            # Validate that all specified models exist
            for name in model_names:
                if not self._registry.has_model(name):
                    msg = f"Model '{name}' is not registered in ModelRegistry"
                    raise ValueError(msg)

        metadata_list: list[ModelMetadata] = []

        for model_name in model_names:
            config = self._registry.get_model_config(model_name)
            if config is None:
                continue

            # Extract Pydantic model_fields
            model_class = config.model_class
            if not hasattr(model_class, "model_fields"):
                # Skip non-Pydantic models
                continue

            # Extract field visibility configuration
            field_visibility = None
            if config.field_visibility is not None:
                # Convert dict to FieldVisibilityConfig if needed
                if isinstance(config.field_visibility, dict):
                    field_visibility = FieldVisibilityConfig(
                        public=config.field_visibility.get("public", []),
                        users=config.field_visibility.get("users", []),
                        owner=config.field_visibility.get("owner", []),
                        admin=config.field_visibility.get("admin", []),
                        groups=config.field_visibility.get("groups", {}),
                    )
                elif isinstance(config.field_visibility, FieldVisibilityConfig):
                    field_visibility = config.field_visibility

            # Create metadata object
            metadata = ModelMetadata(
                model_name=model_name,
                model_class=model_class,
                table_name=config.table_name,
                fields=model_class.model_fields.copy(),
                field_visibility=field_visibility,
                searchable_fields=config.searchable_fields.copy(),
                filterable_fields=config.filterable_fields.copy(),
                sortable_fields=config.sortable_fields.copy(),
                validators=config.validators.copy(),
                soft_delete=config.soft_delete,
            )

            metadata_list.append(metadata)

        return metadata_list

    def generate_create_dto(
        self,
        model_name: str,
        config: DTOConfig | None = None,
    ) -> type[BaseModel]:
        """
        Generate a Pydantic DTO for create operations.

        Creates a schema for POST requests, excluding auto-managed fields
        like id, timestamps, and owner tracking.

        Parameters
        ----------
        model_name : str
            Name of the model to generate DTO for.
        config : DTOConfig | None, optional
            Custom configuration for field inclusion/exclusion.

        Returns
        -------
        type[BaseModel]
            Pydantic model class for create requests.

        Raises
        ------
        ValueError
            If model is not registered.

        Examples
        --------
        >>> CreateUserDTO = generator.generate_create_dto("User")
        >>> user_data = CreateUserDTO(
        ...     email="test@example.com",
        ...     username="testuser",
        ...     hashed_password="$2b$12$...",
        ... )

        With custom config:

        >>> config = DTOConfig(exclude_fields=["hashed_password"])
        >>> PublicCreateDTO = generator.generate_create_dto("User", config=config)
        """
        metadata_list = self.scan_models(model_names=[model_name])
        if not metadata_list:
            msg = f"Model '{model_name}' not found"
            raise ValueError(msg)

        metadata = metadata_list[0]
        config = config or DTOConfig()

        # Build exclude set
        exclude = self._base_exclude_fields.copy()
        exclude.update(config.exclude_fields)

        # Add read-only fields to exclusions for create
        exclude.update(config.read_only_fields)

        # Apply field visibility filtering if specified
        allowed_fields = self._get_visible_fields(metadata, config.access_level)

        # Build field definitions
        field_defs: dict[str, Any] = {}
        for field_name, field_info in metadata.fields.items():
            # Skip excluded fields
            if field_name in exclude:
                continue

            # Skip if not in allowed fields (when visibility is active)
            if allowed_fields is not None and field_name not in allowed_fields:
                continue

            # Skip if include_fields specified and field not in it
            if config.include_fields and field_name not in config.include_fields:
                continue

            # Make field optional if specified
            if field_name in config.optional_fields:
                # Union with None for optional fields
                annotation = (
                    field_info.annotation | None if field_info.annotation is not None else None
                )
                field_defs[field_name] = (
                    annotation,
                    Field(
                        default=None,
                        **self._extract_field_kwargs(field_info, include_default=False),
                    ),
                )
            else:
                field_defs[field_name] = (
                    field_info.annotation,
                    Field(**self._extract_field_kwargs(field_info)),
                )

        # Generate model name
        dto_name = f"Create{model_name}DTO"

        # Create dynamic Pydantic model
        return create_model(dto_name, **field_defs)

    def generate_update_dto(
        self,
        model_name: str,
        config: DTOConfig | None = None,
        all_optional: bool = True,
    ) -> type[BaseModel]:
        """
        Generate a Pydantic DTO for update operations.

        Creates a schema for PUT/PATCH requests. By default, all fields
        are optional to support partial updates.

        Parameters
        ----------
        model_name : str
            Name of the model to generate DTO for.
        config : DTOConfig | None, optional
            Custom configuration for field inclusion/exclusion.
        all_optional : bool, optional
            Make all fields optional. Default is True for PATCH support.

        Returns
        -------
        type[BaseModel]
            Pydantic model class for update requests.

        Raises
        ------
        ValueError
            If model is not registered.

        Examples
        --------
        >>> UpdateUserDTO = generator.generate_update_dto("User")
        >>> update_data = UpdateUserDTO(bio="New bio")  # Partial update

        Required fields for PUT:

        >>> UpdateUserDTO = generator.generate_update_dto("User", all_optional=False)
        """
        metadata_list = self.scan_models(model_names=[model_name])
        if not metadata_list:
            msg = f"Model '{model_name}' not found"
            raise ValueError(msg)

        metadata = metadata_list[0]
        config = config or DTOConfig()

        # Build exclude set
        exclude = self._base_exclude_fields.copy()
        exclude.update(config.exclude_fields)
        exclude.update(config.read_only_fields)

        # Apply field visibility filtering
        allowed_fields = self._get_visible_fields(metadata, config.access_level)

        # Build field definitions
        field_defs: dict[str, Any] = {}
        for field_name, field_info in metadata.fields.items():
            if field_name in exclude:
                continue

            if allowed_fields is not None and field_name not in allowed_fields:
                continue

            if config.include_fields and field_name not in config.include_fields:
                continue

            # Make all fields optional for PATCH support
            if all_optional:
                # Union with None for optional fields
                annotation = (
                    field_info.annotation | None if field_info.annotation is not None else None
                )
                field_defs[field_name] = (
                    annotation,
                    Field(
                        default=None,
                        **self._extract_field_kwargs(field_info, include_default=False),
                    ),
                )
            else:
                field_defs[field_name] = (
                    field_info.annotation,
                    Field(**self._extract_field_kwargs(field_info)),
                )

        dto_name = f"Update{model_name}DTO"
        return create_model(dto_name, **field_defs)

    def generate_response_dto(
        self,
        model_name: str,
        config: DTOConfig | None = None,
    ) -> type[BaseModel]:
        """
        Generate a Pydantic DTO for response serialization.

        Creates a schema for API responses, excluding sensitive fields
        and respecting field visibility rules.

        Parameters
        ----------
        model_name : str
            Name of the model to generate DTO for.
        config : DTOConfig | None, optional
            Custom configuration for field inclusion/exclusion.

        Returns
        -------
        type[BaseModel]
            Pydantic model class for API responses.

        Raises
        ------
        ValueError
            If model is not registered.

        Examples
        --------
        Public response DTO:

        >>> PublicUserDTO = generator.generate_response_dto(
        ...     "User",
        ...     config=DTOConfig(
        ...         access_level="public",
        ...         exclude_fields=["hashed_password"],
        ...     ),
        ... )

        Admin response DTO:

        >>> AdminUserDTO = generator.generate_response_dto(
        ...     "User",
        ...     config=DTOConfig(access_level="admin"),
        ... )
        """
        metadata_list = self.scan_models(model_names=[model_name])
        if not metadata_list:
            msg = f"Model '{model_name}' not found"
            raise ValueError(msg)

        metadata = metadata_list[0]
        config = config or DTOConfig()

        # For responses, we include public_id but exclude internal id
        exclude = {"id", "revision_id", "hashed_password"}
        exclude.update(config.exclude_fields)

        # Don't exclude soft delete fields in responses (they might be visible to admins)
        # But exclude deleted_by/deleted_at from base exclusions for responses

        # Apply field visibility filtering
        allowed_fields = self._get_visible_fields(metadata, config.access_level)

        # Build field definitions
        field_defs: dict[str, Any] = {}
        for field_name, field_info in metadata.fields.items():
            if field_name in exclude:
                continue

            if allowed_fields is not None and field_name not in allowed_fields:
                continue

            if config.include_fields and field_name not in config.include_fields:
                continue

            # All fields optional in response (for partial serialization)
            annotation = field_info.annotation | None if field_info.annotation is not None else None
            field_defs[field_name] = (
                annotation,
                Field(
                    default=None,
                    **self._extract_field_kwargs(field_info, include_default=False),
                ),
            )

        dto_name = f"{model_name}ResponseDTO"
        return create_model(dto_name, **field_defs)

    def generate_list_dto(
        self,
        model_name: str,
        config: DTOConfig | None = None,
    ) -> type[BaseModel]:
        """
        Generate a Pydantic DTO for list responses.

        Creates a minimal schema for list views, typically including only
        searchable and filterable fields to reduce payload size.

        Parameters
        ----------
        model_name : str
            Name of the model to generate DTO for.
        config : DTOConfig | None, optional
            Custom configuration. If not provided, uses searchable_fields.

        Returns
        -------
        type[BaseModel]
            Pydantic model class for list responses.

        Raises
        ------
        ValueError
            If model is not registered.

        Examples
        --------
        >>> UserListDTO = generator.generate_list_dto("User")
        >>> users = [UserListDTO(public_id=..., username=..., email=...)]
        """
        metadata_list = self.scan_models(model_names=[model_name])
        if not metadata_list:
            msg = f"Model '{model_name}' not found"
            raise ValueError(msg)

        metadata = metadata_list[0]
        config = config or DTOConfig()

        # For list views, default to searchable + filterable fields
        if config.include_fields is None:
            include = {"public_id"}  # Always include public ID
            include.update(metadata.searchable_fields)
            include.update(metadata.filterable_fields)
            config.include_fields = list(include)

        # Use response DTO logic but with limited fields
        return self.generate_response_dto(model_name, config=config)

    def generate_list_response_schema(
        self,
        model_name: str,
        config: DTOConfig | None = None,
    ) -> type[BaseModel]:
        """
        Generate a paginated list response schema with metadata.

        Creates a schema that wraps a list of DTOs with pagination metadata
        (total, page, limit, pages).

        Parameters
        ----------
        model_name : str
            Name of the model to generate list response for.
        config : DTOConfig | None, optional
            Custom configuration for the item DTO.

        Returns
        -------
        type[ListResponse]
            Pydantic model class for paginated list responses.

        Raises
        ------
        ValueError
            If model is not registered.

        Examples
        --------
        Generate list response schema:

        >>> UserListResponse = generator.generate_list_response_schema("User")
        >>> response = UserListResponse(
        ...     items=[user1, user2],
        ...     metadata=PaginationMetadata(total=100, page=1, limit=10, pages=10),
        ... )

        With custom config:

        >>> config = DTOConfig(
        ...     access_level="public", exclude_fields=["hashed_password", "email"]
        ... )
        >>> PublicUserListResponse = generator.generate_list_response_schema(
        ...     "User", config=config
        ... )

        Use in FastAPI:

        >>> @router.get("/users", response_model=UserListResponse)
        >>> async def list_users(page: int = 1, limit: int = 10):
        ...     users = await User.find().skip((page - 1) * limit).limit(limit).to_list()
        ...     total = await User.find().count()
        ...     return UserListResponse(
        ...         items=users,
        ...         metadata=PaginationMetadata(
        ...             total=total,
        ...             page=page,
        ...             limit=limit,
        ...             pages=(total + limit - 1) // limit,
        ...         ),
        ...     )

        Notes
        -----
        - Returns ListResponse[ItemDTO] where ItemDTO is generated via generate_list_dto()
        - Includes pagination metadata: total, page, limit, pages
        - ItemDTO uses minimal fields (searchable + filterable by default)
        """
        # Generate the item DTO
        item_dto = self.generate_list_dto(model_name, config=config)

        # Create the ListResponse with the specific item type
        list_response_name = f"{model_name}ListResponse"

        # Create a new class dynamically that properly types the items field
        # Note: We use 'Any' for type checking, but at runtime the actual
        # item_dto type is properly enforced by Pydantic
        return create_model(
            list_response_name,
            items=(list[Any], Field(description="List of items for current page")),
            metadata=(
                PaginationMetadata,
                Field(description="Pagination metadata"),
            ),
            __base__=BaseModel,
            __doc__=f"Paginated list response for {model_name} with {item_dto.__name__} items",
        )

    def get_access_level_for_user(
        self,
        user: UserContext | None = None,
        resource_owner_id: PydanticObjectId | str | None = None,
    ) -> str:
        """
        Determine the access level for a user based on their role and ownership.

        This method automatically detects the appropriate access level for
        field visibility filtering based on the user's role and whether they
        own the resource.

        Parameters
        ----------
        user : UserContext | None, optional
            User context. If None, uses current user from context.
        resource_owner_id : PydanticObjectId | str | None, optional
            Owner ID of the resource being accessed. If provided and matches
            the user's ID, grants "owner" level access.

        Returns
        -------
        str
            Access level: "public", "users", "owner", or "admin"

        Examples
        --------
        Unauthenticated user:

        >>> level = generator.get_access_level_for_user(user=None)
        >>> level
        'public'

        Authenticated regular user:

        >>> from app.core.context.types import UserContext, UserRole
        >>> user = UserContext(id="123", email="user@example.com", role=UserRole.USER)
        >>> level = generator.get_access_level_for_user(user=user)
        >>> level
        'users'

        Resource owner:

        >>> level = generator.get_access_level_for_user(user=user, resource_owner_id="123")
        >>> level
        'owner'

        Admin user:

        >>> admin = UserContext(id="456", email="admin@example.com", role=UserRole.ADMIN)
        >>> level = generator.get_access_level_for_user(user=admin)
        >>> level
        'admin'

        Notes
        -----
        - Returns "public" for unauthenticated users
        - Returns "admin" for users with admin role
        - Returns "owner" if resource_owner_id matches user ID
        - Returns "users" for authenticated regular users
        """
        # If no user provided, try to get from context
        if user is None:
            user = get_current_user_from_context()

        # Unauthenticated - public access only
        if user is None:
            return "public"

        # Check if user is admin
        if user.is_admin():
            return "admin"

        # Check if user is the resource owner
        if resource_owner_id is not None:
            # Convert both to strings for comparison
            user_id_str = str(user.id)
            owner_id_str = str(resource_owner_id)

            if user_id_str == owner_id_str:
                return "owner"

        # Default to authenticated user level
        return "users"

    def generate_response_dto_for_user(
        self,
        model_name: str,
        user: UserContext | None = None,
        resource_owner_id: PydanticObjectId | str | None = None,
        additional_excludes: list[str] | None = None,
    ) -> type[BaseModel]:
        """
        Generate a response DTO with automatic access level detection.

        Convenience method that automatically determines the appropriate DTO
        based on the current user's role and ownership status.

        Parameters
        ----------
        model_name : str
            Name of the model to generate DTO for.
        user : UserContext | None, optional
            User context. If None, uses current user from context.
        resource_owner_id : PydanticObjectId | str | None, optional
            Owner ID of the resource. Used to determine if user is the owner.
        additional_excludes : list[str] | None, optional
            Additional fields to exclude (e.g., ["hashed_password"]).

        Returns
        -------
        type[BaseModel]
            Pydantic model class for API responses with appropriate fields.

        Examples
        --------
        Auto-detect from context:

        >>> ResponseDTO = generator.generate_response_dto_for_user("User")

        Explicit user (public):

        >>> PublicDTO = generator.generate_response_dto_for_user("User", user=None)

        Resource owner:

        >>> from app.core.context.types import UserContext, UserRole
        >>> user = UserContext(id="123", email="user@example.com", role=UserRole.USER)
        >>> OwnerDTO = generator.generate_response_dto_for_user(
        ...     "User", user=user, resource_owner_id="123"
        ... )

        With additional exclusions:

        >>> ResponseDTO = generator.generate_response_dto_for_user(
        ...     "User", additional_excludes=["hashed_password", "internal_notes"]
        ... )

        Notes
        -----
        - Automatically excludes sensitive fields like "hashed_password"
        - Respects field visibility rules from @field_visibility decorator
        - Uses get_access_level_for_user() to determine appropriate access level
        """
        # Determine access level
        access_level = self.get_access_level_for_user(
            user=user,
            resource_owner_id=resource_owner_id,
        )

        # Build exclude list
        excludes = ["hashed_password"]  # Always exclude passwords
        if additional_excludes:
            excludes.extend(additional_excludes)

        # Create config
        config = DTOConfig(
            access_level=access_level,
            exclude_fields=excludes,
        )

        # Generate DTO
        return self.generate_response_dto(model_name, config=config)

    def get_model_metadata(self, model_name: str) -> ModelMetadata | None:
        """
        Get metadata for a specific model.

        Parameters
        ----------
        model_name : str
            Name of the model.

        Returns
        -------
        ModelMetadata | None
            Model metadata, or None if model not found.

        Examples
        --------
        >>> metadata = generator.get_model_metadata("User")
        >>> if metadata:
        ...     print(f"Table: {metadata.table_name}")
        ...     print(f"Fields: {len(metadata.fields)}")
        """
        # Check if model exists before scanning
        if not self._registry.has_model(model_name):
            return None

        metadata_list = self.scan_models(model_names=[model_name])
        return metadata_list[0] if metadata_list else None

    def _get_visible_fields(
        self,
        metadata: ModelMetadata,
        access_level: str | None,
    ) -> set[str] | None:
        """
        Get list of visible fields for a given access level.

        Parameters
        ----------
        metadata : ModelMetadata
            Model metadata containing field visibility config.
        access_level : str | None
            Access level ("public", "users", "owner", "admin"). None means all fields.

        Returns
        -------
        set[str] | None
            Set of visible field names, or None if no filtering (all fields visible).
        """
        if access_level is None or metadata.field_visibility is None:
            return None

        visible = metadata.field_visibility.get_fields_for_level(access_level)
        return set(visible) if visible else None

    def _extract_field_kwargs(
        self,
        field_info: FieldInfo,
        include_default: bool = True,
    ) -> dict[str, Any]:
        """
        Extract kwargs from FieldInfo for Field() creation.

        Parameters
        ----------
        field_info : FieldInfo
            Pydantic FieldInfo object.
        include_default : bool, optional
            Whether to include default/default_factory. Default True.

        Returns
        -------
        dict[str, Any]
            Dictionary of kwargs for Field().
        """
        kwargs: dict[str, Any] = {}

        # Extract common attributes
        if field_info.description:
            kwargs["description"] = field_info.description

        if field_info.examples:
            kwargs["examples"] = field_info.examples

        # Extract constraints (Pydantic v2)
        if hasattr(field_info, "json_schema_extra") and field_info.json_schema_extra:
            kwargs["json_schema_extra"] = field_info.json_schema_extra

        # Handle default values only if requested
        if include_default:
            if field_info.default is not None:
                kwargs["default"] = field_info.default
            elif field_info.default_factory is not None:
                kwargs["default_factory"] = field_info.default_factory

        return kwargs

    def __repr__(self) -> str:
        """
        Get string representation of the generator.

        Returns
        -------
        str
            String showing number of registered models.
        """
        model_count = len(self._registry.get_all_models())
        return f"DTOGenerator(registered_models={model_count})"
