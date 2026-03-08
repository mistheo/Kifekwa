"""
YAML configuration loader for kifekwa framework.

This module provides functionality to load and validate YAML configuration files.
It integrates with the existing Pydantic-based settings system.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ValidationError, field_validator

logger = logging.getLogger(__name__)


class ModelAuthConfig(BaseModel):
    """
    Authentication configuration for model CRUD operations.

    Attributes
    ----------
    get_all : str | None
        Authentication level for listing records (public, users, owner, admin)
    get_one : str | None
        Authentication level for retrieving a single record
    create : str | None
        Authentication level for creating records
    update : str | None
        Authentication level for updating records
    delete : str | None
        Authentication level for deleting records
    """

    get_all: str | None = None
    get_one: str | None = None
    create: str | None = None
    update: str | None = None
    delete: str | None = None


class ModelFieldVisibilityConfig(BaseModel):
    """
    Field visibility configuration for a model.

    Attributes
    ----------
    public : list[str] | None
        Fields visible to everyone (unauthenticated users)
    users : list[str] | None
        Fields visible to authenticated users
    owner : list[str] | None
        Fields visible to resource owners
    admin : list[str] | None
        Fields visible to administrators
    groups : dict[str, list[str]] | None
        Fields visible to specific user groups
    """

    public: list[str] | None = None
    users: list[str] | None = None
    owner: list[str] | None = None
    admin: list[str] | None = None
    groups: dict[str, list[str]] | None = None


class ModelRateLimitConfig(BaseModel):
    """
    Rate limiting configuration for model operations.

    Attributes
    ----------
    get_all : str | None
        Rate limit for listing (e.g., "100/hour")
    get_one : str | None
        Rate limit for retrieving single record
    create : str | None
        Rate limit for creating records
    update : str | None
        Rate limit for updating records
    delete : str | None
        Rate limit for deleting records
    """

    get_all: str | None = None
    get_one: str | None = None
    create: str | None = None
    update: str | None = None
    delete: str | None = None


class ModelConfig(BaseModel):
    """
    Complete configuration for a single model.

    This schema validates the structure of model configurations
    in YAML files according to the kifekwa CDC specifications.

    Attributes
    ----------
    table_name : str | None
        MongoDB collection name
    description : str | None
        Model description
    auth : ModelAuthConfig | None
        Authentication configuration for CRUD operations
    field_visibility : ModelFieldVisibilityConfig | None
        Field visibility configuration
    rate_limit : ModelRateLimitConfig | None
        Rate limiting configuration
    soft_delete : bool | None
        Enable/disable soft delete (default: True)
    admin_ui : bool | None
        Enable/disable admin UI for this model
    searchable : bool | None
        Enable/disable full-text search
    enable_external_config : bool | None
        Allow external configuration override
    endpoints : dict[str, Any] | None
        Custom endpoint configuration
    """

    table_name: str | None = None
    description: str | None = None
    auth: ModelAuthConfig | dict[str, Any] | None = None
    field_visibility: ModelFieldVisibilityConfig | dict[str, Any] | None = None
    rate_limit: ModelRateLimitConfig | dict[str, Any] | None = None
    soft_delete: bool | None = None
    admin_ui: bool | None = None
    searchable: bool | None = None
    enable_external_config: bool | None = None
    endpoints: dict[str, Any] | None = None

    @field_validator("auth", mode="before")
    @classmethod
    def validate_auth(cls, v: Any) -> Any:
        """Allow both ModelAuthConfig and plain dict."""
        if v is not None and isinstance(v, dict):
            return ModelAuthConfig(**v)
        return v

    @field_validator("field_visibility", mode="before")
    @classmethod
    def validate_field_visibility(cls, v: Any) -> Any:
        """Allow both ModelFieldVisibilityConfig and plain dict."""
        if v is not None and isinstance(v, dict):
            return ModelFieldVisibilityConfig(**v)
        return v

    @field_validator("rate_limit", mode="before")
    @classmethod
    def validate_rate_limit(cls, v: Any) -> Any:
        """Allow both ModelRateLimitConfig and plain dict."""
        if v is not None and isinstance(v, dict):
            return ModelRateLimitConfig(**v)
        return v


class YAMLConfigSchema(BaseModel):
    """
    Base schema for YAML configuration validation.

    This class provides structure validation for YAML configuration files.
    Extend this class to define specific configuration schemas.

    Attributes
    ----------
    app : Dict[str, Any]
        Application-level configuration
    database : Dict[str, Any]
        Database configuration (MongoDB, Redis, etc.)
    security : Dict[str, Any]
        Security-related configuration (JWT, CORS, etc.)
    models : Dict[str, ModelConfig]
        Model-specific configurations (for @crud_model decorator override)
    custom : Dict[str, Any]
        Custom configuration section
    """

    app: dict[str, Any] | None = None
    database: dict[str, Any] | None = None
    security: dict[str, Any] | None = None
    models: dict[str, ModelConfig | dict[str, Any]] | None = None
    custom: dict[str, Any] | None = None

    @field_validator("app", "database", "security", "custom")
    @classmethod
    def validate_dict_not_empty(cls, v: dict[str, Any] | None) -> dict[str, Any] | None:
        """
        Validate that configuration sections are not empty if provided.

        Parameters
        ----------
        v : Optional[Dict[str, Any]]
            Configuration section dictionary

        Returns
        -------
        Optional[Dict[str, Any]]
            Validated configuration section

        Raises
        ------
        ValueError
            If the section is an empty dictionary
        """
        if v is not None and len(v) == 0:
            msg = "Configuration section cannot be empty"
            raise ValueError(msg)
        return v

    @field_validator("models", mode="before")
    @classmethod
    def validate_models(cls, v: Any) -> dict[str, ModelConfig | dict[str, Any]] | None:
        """
        Validate models section structure.

        Converts dict values to ModelConfig instances.

        Parameters
        ----------
        v : Any
            Models configuration

        Returns
        -------
        dict[str, ModelConfig | dict[str, Any]] | None
            Validated models configuration
        """
        if v is None:
            return None

        if not isinstance(v, dict):
            msg = "Models section must be a dictionary"
            raise TypeError(msg)

        if len(v) == 0:
            msg = "Models section cannot be empty"
            raise ValueError(msg)

        # Convert each model config to ModelConfig instance
        validated: dict[str, ModelConfig | dict[str, Any]] = {}
        for model_name, model_config in v.items():
            if isinstance(model_config, dict):
                try:
                    validated[model_name] = ModelConfig(**model_config)
                except ValidationError as e:
                    logger.warning(
                        "Validation warning for model '%s': %s. Using raw dict.",
                        model_name,
                        e,
                    )
                    validated[model_name] = model_config
            else:
                validated[model_name] = model_config

        return validated


class YAMLConfigLoader:
    """
    YAML configuration loader with validation support.

    This class handles loading YAML files, parsing their contents,
    and validating the structure against a defined schema.

    Examples
    --------
    >>> loader = YAMLConfigLoader()
    >>> config = loader.load_config("config.yaml")
    >>> print(config["app"]["name"])
    kifekwa

    >>> loader = YAMLConfigLoader(schema=YAMLConfigSchema)
    >>> config = loader.load_config("config.yaml", validate=True)
    """

    def __init__(self, schema: type[BaseModel] | None = None, strict: bool = False) -> None:
        """
        Initialize the YAML configuration loader.

        Parameters
        ----------
        schema : Optional[type[BaseModel]], optional
            Pydantic model to validate the configuration against, by default None
        strict : bool, optional
            If True, raises exception on validation errors. If False, logs warnings,
            by default False
        """
        self.schema = schema or YAMLConfigSchema
        self.strict = strict

    def load_config(self, file_path: str | Path, validate: bool = True) -> dict[str, Any]:
        """
        Load and parse a YAML configuration file.

        Parameters
        ----------
        file_path : str | Path
            Path to the YAML configuration file
        validate : bool, optional
            Whether to validate the structure against the schema, by default True

        Returns
        -------
        Dict[str, Any]
            Parsed configuration dictionary

        Raises
        ------
        FileNotFoundError
            If the configuration file doesn't exist
        yaml.YAMLError
            If the YAML file is malformed
        ValidationError
            If validation is enabled and the structure is invalid (strict mode only)

        Examples
        --------
        >>> loader = YAMLConfigLoader()
        >>> config = loader.load_config("config.yaml")
        >>> config = loader.load_config(Path("config.yaml"), validate=False)
        """
        path = Path(file_path)

        if not path.exists():
            msg = f"Configuration file not found: {file_path}"
            raise FileNotFoundError(msg)

        if not path.is_file():
            msg = f"Path is not a file: {file_path}"
            raise ValueError(msg)

        config_data = self._parse_yaml(path)

        if validate:
            self._validate_config(config_data)

        return config_data

    def _parse_yaml(self, file_path: Path) -> dict[str, Any]:
        """
        Parse YAML file contents.

        Parameters
        ----------
        file_path : Path
            Path to the YAML file

        Returns
        -------
        Dict[str, Any]
            Parsed YAML data as dictionary

        Raises
        ------
        yaml.YAMLError
            If the YAML file is malformed or invalid
        """
        try:
            with file_path.open(encoding="utf-8") as f:
                data = yaml.safe_load(f)
                if data is None:
                    return {}
                if not isinstance(data, dict):
                    msg = f"YAML root must be a mapping/dictionary, got {type(data).__name__}"
                    raise TypeError(msg)
                return data
        except yaml.YAMLError as e:
            msg = f"Failed to parse YAML file '{file_path}': {e!s}"
            raise yaml.YAMLError(msg) from e

    def _validate_config(self, config_data: dict[str, Any]) -> None:
        """
        Validate configuration data against the schema.

        Parameters
        ----------
        config_data : Dict[str, Any]
            Configuration data to validate

        Raises
        ------
        ValidationError
            If validation fails and strict mode is enabled
        """
        try:
            self.schema(**config_data)
        except ValidationError as e:
            if self.strict:
                raise
            logger.warning("Configuration validation warning: %s", e)

    def load_multiple(self, file_paths: list[str | Path], validate: bool = True) -> dict[str, Any]:
        """
        Load and merge multiple YAML configuration files.

        Later files override earlier files for duplicate keys.

        Parameters
        ----------
        file_paths : list[str | Path]
            List of paths to YAML configuration files
        validate : bool, optional
            Whether to validate each file against the schema, by default True

        Returns
        -------
        Dict[str, Any]
            Merged configuration dictionary

        Examples
        --------
        >>> loader = YAMLConfigLoader()
        >>> config = loader.load_multiple(["base.yaml", "override.yaml"])
        """
        merged_config: dict[str, Any] = {}

        for file_path in file_paths:
            config = self.load_config(file_path, validate=validate)
            merged_config = self._deep_merge(merged_config, config)

        return merged_config

    def _deep_merge(self, base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
        """
        Deep merge two dictionaries.

        Parameters
        ----------
        base : Dict[str, Any]
            Base configuration dictionary
        override : Dict[str, Any]
            Override configuration dictionary

        Returns
        -------
        Dict[str, Any]
            Merged dictionary with override values taking precedence
        """
        result = base.copy()

        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value

        return result

    def dump_config(
        self, config_data: dict[str, Any], file_path: str | Path, validate: bool = True
    ) -> None:
        """
        Write configuration data to a YAML file.

        Parameters
        ----------
        config_data : Dict[str, Any]
            Configuration data to write
        file_path : str | Path
            Output file path
        validate : bool, optional
            Whether to validate before writing, by default True

        Raises
        ------
        ValidationError
            If validation is enabled and data is invalid (strict mode only)
        """
        if validate:
            self._validate_config(config_data)

        path = Path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("w", encoding="utf-8") as f:
            yaml.safe_dump(
                config_data,
                f,
                default_flow_style=False,
                allow_unicode=True,
                sort_keys=False,
            )


def load_yaml_config(
    file_path: str | Path,
    schema: type[BaseModel] | None = None,
    validate: bool = True,
    strict: bool = False,
) -> dict[str, Any]:
    """
    Load a YAML configuration file.

    Parameters
    ----------
    file_path : str | Path
        Path to the YAML configuration file
    schema : Optional[type[BaseModel]], optional
        Pydantic model to validate against, by default YAMLConfigSchema
    validate : bool, optional
        Whether to validate the structure, by default True
    strict : bool, optional
        If True, raises exception on validation errors, by default False

    Returns
    -------
    Dict[str, Any]
        Parsed configuration dictionary

    Examples
    --------
    >>> config = load_yaml_config("config.yaml")
    >>> config = load_yaml_config("config.yaml", schema=CustomSchema, strict=True)
    """
    loader = YAMLConfigLoader(schema=schema, strict=strict)
    return loader.load_config(file_path, validate=validate)
