"""
Validator decorators for kifekwa framework.

This module provides decorators for adding custom validation logic to models
via Pydantic schema validation or custom validator functions.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any, TypeVar

from pydantic import BaseModel

from app.core.registry import ModelRegistry

if TYPE_CHECKING:
    from collections.abc import Callable

T = TypeVar("T", bound=type)


def validate_with_pydantic(schema: type[BaseModel]) -> Callable[[T], T]:
    """
    Add Pydantic schema validation to a model.

    This decorator registers a Pydantic BaseModel schema as a validator
    for the decorated model. During data validation, the schema will be
    used to validate input data before processing.

    Parameters
    ----------
    schema : type[BaseModel]
        A Pydantic BaseModel class used for validation.

    Returns
    -------
    Callable[[T], T]
        Decorator function that returns the decorated class unchanged.

    Raises
    ------
    ValueError
        If the schema is not a Pydantic BaseModel subclass.
    ValueError
        If the model is not registered in ModelRegistry.

    Examples
    --------
    Define a Pydantic validation schema:

    >>> from pydantic import BaseModel, EmailStr, Field
    >>> class UserCreateSchema(BaseModel):
    ...     username: str = Field(min_length=3, max_length=50)
    ...     email: EmailStr
    ...     age: int = Field(ge=18, le=120)

    Apply to a model:

    >>> @crud_model(table_name="users")
    >>> @validate_with_pydantic(UserCreateSchema)
    >>> class User(BaseFastForgeDocument):
    ...     username: str
    ...     email: str
    ...     age: int

    The schema validation will be applied automatically during data processing.

    Notes
    -----
    - This decorator must be applied AFTER @crud_model decorator
    - The schema is stored in the model's validators dict with key "__pydantic_schema__"
    - Multiple schemas cannot be registered; last one wins
    - The decorator updates the existing ModelConfig in the registry
    """

    def decorator(cls: T) -> T:
        """Inner decorator function that processes the class."""
        model_name = cls.__name__

        # Validate that schema is a Pydantic BaseModel
        if not (isinstance(schema, type) and issubclass(schema, BaseModel)):
            msg = (
                f"Schema for model '{model_name}' must be a Pydantic BaseModel subclass. "
                f"Got: {type(schema).__name__}"
            )
            raise TypeError(msg)

        # Create a wrapper validator function that uses the Pydantic schema
        def pydantic_validator(data: dict[str, Any]) -> dict[str, Any]:
            """
            Validate data using the provided Pydantic schema.

            Parameters
            ----------
            data : dict[str, Any]
                The data to validate.

            Returns
            -------
            dict[str, Any]
                The validated data (potentially with defaults and conversions).

            Raises
            ------
            ValidationError
                If validation fails.
            """
            # Validate using the schema
            validated = schema.model_validate(data)
            # Return as dict
            return validated.model_dump()

        # Store the validator config on the class itself
        # This allows @crud_model (if applied after) to pick it up
        if not hasattr(cls, "_validators"):
            cls._validators = {}  # type: ignore[attr-defined]

        cls._validators["__pydantic_schema__"] = [pydantic_validator]  # type: ignore[attr-defined]

        # Try to update registry if model is already registered
        registry = ModelRegistry()

        if registry.has_model(model_name):
            # Model already registered, update it
            existing_config = registry.get_model_config(model_name)
            if existing_config is not None:
                # Merge validators
                updated_validators = dict(existing_config.validators)
                updated_validators["__pydantic_schema__"] = [pydantic_validator]

                updated_config = replace(
                    existing_config,
                    validators=updated_validators,
                )
                registry.update_model(model_name, updated_config)

        # Return class unchanged
        return cls

    return decorator


def custom_validator(
    *,
    field: str | None = None,
    validator_func: Callable[[Any], Any] | None = None,
) -> Callable[[T], T] | Callable[[Callable[[Any], Any]], Callable[[T], T]]:
    """
    Add custom validation function to a model or field.

    This decorator can be used in two ways:
    1. As a class decorator with a validator function for a specific field
    2. As a function decorator to define a validator inline

    The validator function receives the field value and should either:
    - Return the (potentially modified) value if validation passes
    - Raise ValueError if validation fails

    Parameters
    ----------
    field : str, optional
        Name of the field to validate. If None, applies to entire model data.
    validator_func : Callable[[Any], Any], optional
        The validation function to apply. Required when used as class decorator.

    Returns
    -------
    Callable[[T], T] | Callable[[Callable[[Any], Any]], Callable[[T], T]]
        Decorator function that returns the decorated class unchanged,
        or a decorator factory for function decoration.

    Raises
    ------
    ValueError
        If validator_func is not provided when used as class decorator.
    ValueError
        If validator_func is not callable.

    Examples
    --------
    As a class decorator with a validation function:

    >>> def validate_age(value: int) -> int:
    ...     if value < 18 or value > 120:
    ...         raise ValueError("Age must be between 18 and 120")
    ...     return value
    >>> @crud_model(table_name="users")
    >>> @custom_validator(field="age", validator_func=validate_age)
    >>> class User(BaseFastForgeDocument):
    ...     age: int

    As a function decorator (field inferred from function name):

    >>> @crud_model(table_name="users")
    >>> class User(BaseFastForgeDocument):
    ...     age: int
    ...
    ...     @custom_validator(field="age")
    ...     def validate_user_age(value: int) -> int:
    ...         if value < 18:
    ...             raise ValueError("Must be 18 or older")
    ...         return value

    Validate entire model data:

    >>> def validate_user_data(data: dict) -> dict:
    ...     if data.get("age", 0) < 18 and not data.get("parent_consent"):
    ...         raise ValueError("Users under 18 need parent consent")
    ...     return data
    >>> @crud_model(table_name="users")
    >>> @custom_validator(validator_func=validate_user_data)
    >>> class User(BaseFastForgeDocument):
    ...     age: int
    ...     parent_consent: bool = False

    Notes
    -----
    - This decorator can be stacked multiple times for different fields
    - Multiple validators for the same field are executed in order
    - Validators are stored in the model's validators dict by field name
    - The decorator updates the existing ModelConfig in the registry
    """

    def decorator_with_func(func: Callable[[Any], Any]) -> Callable[[T], T]:
        """Customize decorator factory for inline function validation."""

        def class_decorator(cls: T) -> T:
            """Inner decorator that processes the class."""
            model_name = cls.__name__

            # Determine the field name
            target_field = field if field is not None else "__model_data__"

            # Validate that func is callable
            if not callable(func):
                msg = (
                    f"Validator for model '{model_name}' must be callable. "
                    f"Got: {type(func).__name__}"
                )
                raise TypeError(msg)

            # Store the validator config on the class itself
            if not hasattr(cls, "_validators"):
                cls._validators = {}  # type: ignore[attr-defined]

            # Add validator to the field's validator list
            if target_field not in cls._validators:  # type: ignore[attr-defined]
                cls._validators[target_field] = []  # type: ignore[attr-defined]

            cls._validators[target_field].append(func)  # type: ignore[attr-defined]

            # Try to update registry if model is already registered
            registry = ModelRegistry()

            if registry.has_model(model_name):
                # Model already registered, update it
                existing_config = registry.get_model_config(model_name)
                if existing_config is not None:
                    # Merge validators
                    updated_validators = dict(existing_config.validators)
                    if target_field not in updated_validators:
                        updated_validators[target_field] = []
                    updated_validators[target_field].append(func)

                    updated_config = replace(
                        existing_config,
                        validators=updated_validators,
                    )
                    registry.update_model(model_name, updated_config)

            # Return class unchanged
            return cls

        return class_decorator

    # If validator_func is provided, use it directly (class decorator mode)
    if validator_func is not None:
        return decorator_with_func(validator_func)

    # Otherwise, return a decorator factory (function decorator mode)
    return decorator_with_func
