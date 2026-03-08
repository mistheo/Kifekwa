"""Main RouteGenerator class for automatic CRUD route generation."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast
from uuid import UUID

from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.query import (
    FilterParams,
    GroupFilterParams,
    PaginationParams,
    QueryBuilder,
    SortParams,
)
from app.core.context.user_context import get_current_user_from_context
from app.core.enums.auth import AuthLevel, UserRole
from app.core.enums.crud import CRUDOperation
from app.core.registry import ModelRegistry
from app.models.base import BaseFastForgeDocument  # noqa: TC001
from app.schemas.generator import DTOGenerator, PaginationMetadata

if TYPE_CHECKING:
    from app.core.registry import ModelConfig


class RouteGenerator:
    """
    Generator for automatic CRUD route creation from registered models.

    This class scans the ModelRegistry and generates FastAPI routes for
    CRUD operations. It integrates with DTOGenerator for request/response
    schemas and handles authentication, permissions, and pagination.

    Attributes
    ----------
    _registry : ModelRegistry
        Reference to the model registry singleton.
    _dto_generator : DTOGenerator
        DTO generator for creating request/response schemas.

    Examples
    --------
    Initialize the generator:

    >>> generator = RouteGenerator()

    Generate routes for a model:

    >>> router = generator.generate_crud_routes("User")
    >>> app.include_router(router, prefix="/api/users", tags=["users"])

    Generate routes with custom configuration:

    >>> router = generator.generate_crud_routes(
    ...     "User",
    ...     prefix="/users",
    ...     tags=["users"],
    ...     operations=[CRUDOperation.CREATE, CRUDOperation.READ],
    ... )

    Notes
    -----
    - Automatically generates routes for enabled CRUD operations
    - Respects endpoint configurations from @crud_model decorator
    - Integrates with authentication and permission systems
    - Generates proper OpenAPI documentation
    """

    def __init__(self) -> None:
        """Initialize the RouteGenerator with registry and DTO generator."""
        self._registry = ModelRegistry()
        self._dto_generator = DTOGenerator()

    def generate_crud_routes(
        self,
        model_name: str,
        prefix: str | None = None,
        tags: list[str] | None = None,
        operations: list[CRUDOperation] | None = None,
        include_pagination: bool = True,
    ) -> APIRouter:
        """
        Generate CRUD routes for a registered model.

        Creates a FastAPI router with routes for enabled CRUD operations.
        Routes are configured based on the model's registry configuration.

        Parameters
        ----------
        model_name : str
            Name of the registered model to generate routes for.
        prefix : str | None, optional
            URL prefix for the router (e.g., "/users").
            If None, uses lowercase model name.
        tags : list[str] | None, optional
            OpenAPI tags for the routes.
            If None, uses [model_name.lower()].
        operations : list[CRUDOperation] | None, optional
            Specific operations to generate routes for.
            If None, generates all enabled operations from model config.
        include_pagination : bool, optional
            Whether to add pagination to list endpoints. Default True.

        Returns
        -------
        APIRouter
            Configured FastAPI router with CRUD routes.

        Raises
        ------
        ValueError
            If model is not registered or has no enabled operations.

        Examples
        --------
        Basic usage:

        >>> generator = RouteGenerator()
        >>> router = generator.generate_crud_routes("User")
        >>> app.include_router(router, prefix="/api/users")

        Custom configuration:

        >>> router = generator.generate_crud_routes(
        ...     "User",
        ...     prefix="/users",
        ...     tags=["users", "authentication"],
        ...     operations=[CRUDOperation.CREATE, CRUDOperation.READ],
        ... )

        Without pagination:

        >>> router = generator.generate_crud_routes(
        ...     "User",
        ...     include_pagination=False,
        ... )

        Notes
        -----
        - Routes are generated based on enabled operations in model config
        - Authentication is automatically configured per endpoint
        - DTOs are generated using DTOGenerator
        - Includes proper error handling and validation
        """
        # Get model configuration
        config = self._registry.get_model_config(model_name)
        if config is None:
            msg = f"Model '{model_name}' is not registered in ModelRegistry"
            raise ValueError(msg)

        # Set defaults
        if prefix is None:
            prefix = f"/{model_name.lower()}s"
        if tags is None:
            tags = [model_name.lower()]

        # Determine which operations to generate
        if operations is None:
            # Use all enabled operations from config
            operations = [op for op in CRUDOperation if config.is_endpoint_enabled(op)]

        if not operations:
            msg = f"Model '{model_name}' has no enabled CRUD operations"
            raise ValueError(msg)

        # Create router
        router = APIRouter(prefix=prefix, tags=tags)  # type: ignore[arg-type]

        # Generate routes for each operation
        for operation in operations:
            self._add_operation_route(
                router=router,
                model_name=model_name,
                config=config,
                operation=operation,
                include_pagination=include_pagination,
            )

        return router

    def _get_visible_fields_for_model(
        self,
        model_name: str,
        access_level: str,
    ) -> set[str] | None:
        """
        Get visible fields for a model at a specific access level.

        Parameters
        ----------
        model_name : str
            Name of the model.
        access_level : str
            Access level: "public", "users", "owner", or "admin".

        Returns
        -------
        set[str] | None
            Set of visible field names, or None if no field visibility configured.

        Notes
        -----
        This method retrieves field visibility configuration from the model registry
        and returns the fields visible at the specified access level.
        """
        # Get model config
        model_config = self._registry.get_model_config(model_name)
        if model_config is None or model_config.field_visibility is None:
            return None

        # Get fields for this access level
        fields = model_config.field_visibility.get(access_level, [])

        if not fields:
            return None

        return set(fields)

    def _add_operation_route(
        self,
        router: APIRouter,
        model_name: str,
        config: ModelConfig,
        operation: CRUDOperation,
        include_pagination: bool,
    ) -> None:
        """
        Add a route for a specific CRUD operation.

        Parameters
        ----------
        router : APIRouter
            Router to add the route to.
        model_name : str
            Name of the model.
        config : ModelConfig
            Model configuration.
        operation : CRUDOperation
            Operation to generate route for.
        include_pagination : bool
            Whether to include pagination for list operations.
        """
        if operation == CRUDOperation.CREATE:
            self._add_create_route(router, model_name, config)
        elif operation == CRUDOperation.READ:
            self._add_read_route(router, model_name, config)
        elif operation == CRUDOperation.UPDATE:
            self._add_update_route(router, model_name, config)
        elif operation == CRUDOperation.DELETE:
            self._add_delete_route(router, model_name, config)
        elif operation == CRUDOperation.LIST:
            self._add_list_route(router, model_name, config, include_pagination)

    def _add_create_route(
        self,
        router: APIRouter,
        model_name: str,
        config: ModelConfig,
    ) -> None:
        """Add CREATE route (POST /)."""
        # Generate DTOs
        CreateDTO = self._dto_generator.generate_create_dto(model_name)  # noqa: N806
        ResponseDTO = self._dto_generator.generate_response_dto(model_name)  # noqa: N806

        # Get model class from config
        model_class = config.model_class

        # Factory function that captures DTOs in closure
        def create_endpoint_handler(
            create_dto_type: type,
            response_dto_type: type,
            model_cls: type,
        ) -> Any:
            async def create_item(data: Any) -> Any:
                """
                Create a new item.

                Automatically sets owner_id and created_by from the current user context.
                """
                # Get current user from context
                current_user = get_current_user_from_context()

                # Convert DTO to dict
                data_dict = data.model_dump(exclude_unset=True)

                # Automatically set ownership fields if user is authenticated
                if current_user:
                    # Set created_by to current user's ID
                    data_dict["created_by"] = current_user.id
                    # Set owner_id to current user's ID
                    data_dict["owner_id"] = current_user.id

                # Create document instance
                document = model_cls(**data_dict)

                # Save to database
                await document.insert()

                return document

            # Manually set proper type hints for OpenAPI documentation
            create_item.__annotations__ = {
                "data": create_dto_type,
                "return": response_dto_type,
            }

            return create_item

        # Create handler with captured types
        handler = create_endpoint_handler(CreateDTO, ResponseDTO, model_class)

        # Register route with router
        router.post(
            "/",
            response_model=ResponseDTO,
            status_code=status.HTTP_201_CREATED,
            summary=f"Create {model_name}",
            description=f"Create a new {model_name} instance",
        )(handler)

    def _add_read_route(
        self,
        router: APIRouter,
        model_name: str,
        config: ModelConfig,
    ) -> None:
        """Add READ route (GET /{id}) with field visibility filtering."""
        # Note: We use a base ResponseDTO for OpenAPI docs, but actual response
        # is filtered dynamically based on user's access level
        ResponseDTO = self._dto_generator.generate_response_dto(model_name)  # noqa: N806

        # Get model class from config
        model_class = cast("type[BaseFastForgeDocument]", config.model_class)

        # Get DTO generator instance for field filtering
        dto_generator = self._dto_generator

        @router.get(
            "/{item_id}",
            response_model=ResponseDTO,
            summary=f"Get {model_name}",
            description=f"Get a {model_name} by public ID. Fields returned depend on access level.",
        )
        async def get_item(item_id: str) -> Any:
            """
            Get an item by its public ID with field visibility filtering.

            The fields returned depend on the user's access level:
            - public: Basic public fields only
            - users: Public + user fields (authenticated users)
            - owner: Public + user + owner fields (resource owner)
            - admin: All fields (administrators)

            Parameters
            ----------
            item_id : str
                The public UUID of the item to retrieve.

            Returns
            -------
            Any
                The requested item with fields filtered by access level.

            Raises
            ------
            HTTPException
                404 if item not found or invalid UUID format.
            """
            # Validate and convert to UUID
            try:
                public_id = UUID(item_id)
            except (ValueError, AttributeError):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"{model_name} with ID '{item_id}' not found",
                ) from None

            # Find by public_id
            item = await model_class.find_by_public_id(public_id)

            if item is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"{model_name} with ID '{item_id}' not found",
                )

            # Get current user from context for field filtering
            current_user = get_current_user_from_context()

            # Determine access level based on user and ownership
            access_level = dto_generator.get_access_level_for_user(
                user=current_user,
                resource_owner_id=item.owner_id,
            )

            # Get visible fields for this access level
            visible_fields = self._get_visible_fields_for_model(
                model_name=model_name,
                access_level=access_level,
            )

            # Return item with only visible fields
            if visible_fields is not None:
                return item.model_dump(include=visible_fields, mode="json")

            # No field visibility configured - return all fields
            return item

    def _add_update_route(
        self,
        router: APIRouter,
        model_name: str,
        config: ModelConfig,
    ) -> None:
        """Add UPDATE routes (PUT and PATCH /{id}) with ownership verification."""
        UpdateDTO = self._dto_generator.generate_update_dto(model_name)  # noqa: N806
        ResponseDTO = self._dto_generator.generate_response_dto(model_name)  # noqa: N806

        # Get model class from config
        model_class = cast("type[BaseFastForgeDocument]", config.model_class)

        # Get endpoint configuration for UPDATE operation
        endpoint_config = config.get_endpoint_config(CRUDOperation.UPDATE)
        auth_level = endpoint_config.auth_level if endpoint_config else AuthLevel.AUTHENTICATED

        # Get references for closure
        dto_generator = self._dto_generator
        generator = self

        # Factory function for both PUT and PATCH
        def create_update_handler(
            update_dto_type: type,
            response_dto_type: type,
            model_cls: type[BaseFastForgeDocument],
            partial: bool,
        ) -> Any:
            async def update_item(item_id: str, data: Any) -> Any:
                """
                Update an item with ownership verification.

                Parameters
                ----------
                item_id : str
                    The public UUID of the item to update.
                data : Any
                    Update data (validated by UpdateDTO).

                Returns
                -------
                Any
                    The updated item.

                Raises
                ------
                HTTPException
                    404 if item not found, 400 for invalid UUID,
                    403 if user doesn't have permission to update.
                """
                # Validate and convert to UUID
                try:
                    public_id = UUID(item_id)
                except (ValueError, AttributeError):
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=f"{model_name} with ID '{item_id}' not found",
                    ) from None

                # Find existing item
                item = await model_cls.find_by_public_id(public_id)

                if item is None:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=f"{model_name} with ID '{item_id}' not found",
                    )

                # Get current user for permission checking
                current_user = get_current_user_from_context()

                # Verify permissions based on auth level
                if auth_level == AuthLevel.OWNER:
                    # Must be authenticated
                    if current_user is None:
                        raise HTTPException(
                            status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Authentication required",
                        )

                    # Must be the owner or an admin
                    is_owner = item.owner_id is not None and str(item.owner_id) == current_user.id
                    is_admin = current_user.role in (
                        UserRole.ADMIN.value,
                        UserRole.SUPER_ADMIN.value,
                    )

                    if not (is_owner or is_admin):
                        raise HTTPException(
                            status_code=status.HTTP_403_FORBIDDEN,
                            detail=f"You don't have permission to update this {model_name}",
                        )

                elif auth_level == AuthLevel.ADMIN:
                    # Must be an admin
                    if current_user is None:
                        raise HTTPException(
                            status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Authentication required",
                        )

                    if current_user.role not in (
                        UserRole.ADMIN.value,
                        UserRole.SUPER_ADMIN.value,
                    ):
                        raise HTTPException(
                            status_code=status.HTTP_403_FORBIDDEN,
                            detail="Admin privileges required",
                        )

                elif auth_level == AuthLevel.AUTHENTICATED:
                    # Must be authenticated
                    if current_user is None:
                        raise HTTPException(
                            status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Authentication required",
                        )

                # PUBLIC level: no authentication required

                # Convert DTO to dict, excluding unset fields for partial updates
                update_data = data.model_dump(exclude_unset=partial)

                # Apply updates to the document
                for field, value in update_data.items():
                    setattr(item, field, value)

                # Save (triggers before_event hooks for updated_at)
                await item.save()

                # Determine access level for field filtering
                access_level_for_filter = dto_generator.get_access_level_for_user(
                    user=current_user,
                    resource_owner_id=item.owner_id,
                )

                # Get visible fields for response
                visible_fields = generator._get_visible_fields_for_model(  # noqa: SLF001
                    model_name=model_name,
                    access_level=access_level_for_filter,
                )

                # Return with filtered fields
                if visible_fields is not None:
                    return item.model_dump(include=visible_fields, mode="json")

                return item

            # Set proper type hints for OpenAPI
            update_item.__annotations__ = {
                "item_id": str,
                "data": update_dto_type,
                "return": response_dto_type,
            }

            return update_item

        # PATCH endpoint (partial update)
        patch_handler = create_update_handler(UpdateDTO, ResponseDTO, model_class, partial=True)
        router.patch(
            "/{item_id}",
            response_model=ResponseDTO,
            summary=f"Update {model_name} (partial)",
            description=f"Partially update a {model_name} by ID. Only provided fields are updated.",
        )(patch_handler)

        # PUT endpoint (full update)
        put_handler = create_update_handler(UpdateDTO, ResponseDTO, model_class, partial=False)
        router.put(
            "/{item_id}",
            response_model=ResponseDTO,
            summary=f"Update {model_name} (full)",
            description=f"Fully update a {model_name} by ID. All fields must be provided.",
        )(put_handler)

    def _add_delete_route(
        self,
        router: APIRouter,
        model_name: str,
        config: ModelConfig,
    ) -> None:
        """Add DELETE route (DELETE /{id}) with ownership verification."""
        # Get model class from config
        model_class = cast("type[BaseFastForgeDocument]", config.model_class)

        # Get endpoint configuration for DELETE operation
        endpoint_config = config.get_endpoint_config(CRUDOperation.DELETE)
        auth_level = endpoint_config.auth_level if endpoint_config else AuthLevel.AUTHENTICATED

        @router.delete(
            "/{item_id}",
            status_code=status.HTTP_204_NO_CONTENT,
            summary=f"Delete {model_name}",
            description=(
                f"Delete a {model_name} by ID. "
                "Uses soft delete if enabled, otherwise hard delete."
            ),
        )
        async def delete_item(item_id: str) -> None:
            """
            Delete an item with ownership verification.

            Uses soft delete if the model has soft delete enabled (_soft_delete_enabled=True),
            otherwise performs a hard delete (permanent removal from database).

            Parameters
            ----------
            item_id : str
                The public UUID of the item to delete.

            Raises
            ------
            HTTPException
                404 if item not found, 400 for invalid UUID,
                403 if user doesn't have permission to delete.

            Notes
            -----
            - Soft delete sets is_active=False and preserves the document
            - Hard delete permanently removes the document from the database
            - The current user from context is used as deleted_by for soft delete
            """
            # Validate and convert to UUID
            try:
                public_id = UUID(item_id)
            except (ValueError, AttributeError):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"{model_name} with ID '{item_id}' not found",
                ) from None

            # Find existing item
            item = await model_class.find_by_public_id(public_id)

            if item is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"{model_name} with ID '{item_id}' not found",
                )

            # Get current user for permission checking
            current_user = get_current_user_from_context()

            # Verify permissions based on auth level
            if auth_level == AuthLevel.OWNER:
                # Must be authenticated
                if current_user is None:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Authentication required",
                    )

                # Must be the owner or an admin
                is_owner = item.owner_id is not None and str(item.owner_id) == current_user.id
                is_admin = current_user.role in (
                    UserRole.ADMIN.value,
                    UserRole.SUPER_ADMIN.value,
                )

                if not (is_owner or is_admin):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=f"You don't have permission to delete this {model_name}",
                    )

            elif auth_level == AuthLevel.ADMIN:
                # Must be an admin
                if current_user is None:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Authentication required",
                    )

                if current_user.role not in (
                    UserRole.ADMIN.value,
                    UserRole.SUPER_ADMIN.value,
                ):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Admin privileges required",
                    )

            elif auth_level == AuthLevel.AUTHENTICATED:
                # Must be authenticated
                if current_user is None:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Authentication required",
                    )

            # PUBLIC level: no authentication required

            # Check if soft delete is enabled for this model
            soft_delete_enabled = getattr(model_class, "_soft_delete_enabled", True)
            if soft_delete_enabled:
                # Determine who is deleting the item
                if current_user is not None:
                    # Convert string ID to PydanticObjectId
                    deleted_by_id = PydanticObjectId(current_user.id)
                elif item.owner_id is not None:
                    # Fallback to owner_id if no current user
                    deleted_by_id = item.owner_id
                else:
                    # If no current user and no owner, raise an error
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail="Cannot determine user for soft delete operation",
                    )

                # Perform soft delete
                await item.soft_delete(deleted_by=deleted_by_id)
            else:
                # Hard delete: permanent removal
                await item.delete()

            # Return 204 No Content (no body needed)

    def _add_list_route(
        self,
        router: APIRouter,
        model_name: str,
        config: ModelConfig,
        include_pagination: bool,
    ) -> None:
        """Add LIST route (GET /) with pagination, filtering, and sorting."""
        if include_pagination:
            ListResponseDTO = self._dto_generator.generate_list_response_schema(  # noqa: N806
                model_name
            )
        else:
            ListDTO = self._dto_generator.generate_list_dto(model_name)  # noqa: N806
            # For non-paginated, return list directly
            ListResponseDTO = list[ListDTO]  # type: ignore[valid-type, assignment]  # noqa: N806

        # Get model class from config
        model_class = config.model_class

        # Get references for field filtering
        dto_generator = self._dto_generator
        generator = self

        @router.get(
            "/",
            response_model=ListResponseDTO,
            summary=f"List {model_name}s",
            description=(
                f"Get a list of {model_name} instances with pagination, filtering, and sorting. "
                "Fields returned depend on access level."
            ),
        )
        async def list_items(
            pagination: PaginationParams = Depends(),
            sort: SortParams = Depends(),
            group_filters: GroupFilterParams = Depends(),
            # Dynamic filters as query parameters
            **filter_kwargs: str | int | bool | None,
        ) -> Any:
            """
            List items with pagination, filtering, sorting, and field visibility.

            Fields returned for each item depend on the user's access level:
            - public: Basic public fields only
            - users: Public + user fields (authenticated users)
            - owner: Public + user + owner fields (for items owned by user)
            - admin: All fields (administrators)

            Parameters
            ----------
            pagination : PaginationParams
                Pagination parameters (page, limit).
            sort : SortParams
                Sort parameters (sort_by, sort_order).
            group_filters : GroupFilterParams
                Group filter parameters (group_id, my_groups).
            **filter_kwargs : str | int | bool | None
                Dynamic filter parameters (e.g., email=test@example.com, is_active=true).

            Returns
            -------
            Any
                Paginated list response with items and metadata.

            Notes
            -----
            Only fields defined in model's filterable_fields can be filtered.
            Invalid filter fields are silently ignored.
            Each item in the list is filtered according to user's access level.
            Group filtering requires the model to have a group_id field.
            """
            # Create query builder
            query_builder = QueryBuilder(model_class, config)

            # Parse filter parameters from query kwargs
            filters = FilterParams.from_query_params(**filter_kwargs)

            # Get current user for group filtering
            current_user = get_current_user_from_context()

            # Build query with pagination, filters, sorting, and group filters
            query = await query_builder.build_query(
                pagination=pagination,
                filters=filters if filters.filters else None,
                sort=sort,
                group_filters=group_filters,
                user=current_user,
            )

            # Execute query
            items = await query.to_list()

            # Filter fields for each item based on access level
            filtered_items = []
            for item in items:
                # Determine access level for this specific item
                access_level = dto_generator.get_access_level_for_user(
                    user=current_user,
                    resource_owner_id=item.owner_id,
                )

                # Get visible fields
                visible_fields = generator._get_visible_fields_for_model(  # noqa: SLF001
                    model_name=model_name,
                    access_level=access_level,
                )

                # Filter fields
                if visible_fields is not None:
                    filtered_items.append(item.model_dump(include=visible_fields, mode="json"))
                else:
                    filtered_items.append(item.model_dump(mode="json"))

            if include_pagination:
                # Count total items (including group filters)
                total = await query_builder.count_total(
                    filters=filters if filters.filters else None,
                    group_filters=group_filters,
                    user=current_user,
                )

                # Calculate total pages
                pages = (total + pagination.limit - 1) // pagination.limit

                # Create pagination metadata
                metadata = PaginationMetadata(
                    total=total,
                    page=pagination.page,
                    limit=pagination.limit,
                    pages=pages,
                )

                # Return paginated response with filtered items
                return {
                    "items": filtered_items,
                    "metadata": metadata,
                }

            # Return filtered items directly without pagination
            return filtered_items

    def __repr__(self) -> str:
        """
        Get string representation of the generator.

        Returns
        -------
        str
            String showing number of registered models.
        """
        model_count = len(self._registry.get_all_models())
        return f"RouteGenerator(registered_models={model_count})"
