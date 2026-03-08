"""
Configuration resolver for kifekwa framework.

This module provides the ConfigResolver class for managing configuration
priority and merging from multiple sources (decorators, YAML files, environment).
"""

from __future__ import annotations

import logging
import os
from enum import Enum
from typing import TYPE_CHECKING, Any

from app.config.settings import Settings, get_settings
from app.config.yaml_loader import YAMLConfigLoader

if TYPE_CHECKING:
    from pathlib import Path

logger = logging.getLogger(__name__)


class ConfigPriority(Enum):
    """
    Configuration source priority levels.

    Priority order (lowest to highest):
    1. DECORATOR - Values defined in decorator parameters
    2. YAML - Values from YAML configuration files
    3. ENV - Values from environment variables

    Higher priority sources override lower priority sources during merge.
    """

    DECORATOR = 1
    YAML = 2
    ENV = 3


class ConfigResolver:
    """
    Configuration resolver with priority-based merging.

    This class manages configuration resolution from multiple sources
    with a defined priority order: decorator < yaml < env.

    Attributes
    ----------
    settings : Settings
        Application settings from environment variables
    yaml_loader : YAMLConfigLoader
        YAML configuration loader instance
    yaml_config : dict[str, Any]
        Loaded YAML configuration data

    Examples
    --------
    >>> resolver = ConfigResolver()
    >>> config = resolver.resolve(decorator_config={"timeout": 30})
    >>> print(config["timeout"])
    30

    >>> resolver = ConfigResolver(yaml_path="config.yaml")
    >>> config = resolver.resolve(
    ...     decorator_config={"timeout": 30}, env_overrides={"TIMEOUT": "60"}
    ... )
    >>> print(config["timeout"])
    60
    """

    def __init__(
        self,
        yaml_path: str | Path | None = None,
        settings: Settings | None = None,
        yaml_loader: YAMLConfigLoader | None = None,
    ) -> None:
        """
        Initialize the configuration resolver.

        Parameters
        ----------
        yaml_path : str | Path | None, optional
            Path to YAML configuration file, by default None
        settings : Settings | None, optional
            Application settings instance, by default None (uses get_settings())
        yaml_loader : YAMLConfigLoader | None, optional
            YAML loader instance, by default None (creates new instance)
        """
        self.settings = settings or get_settings()
        self.yaml_loader = yaml_loader or YAMLConfigLoader()
        self.yaml_config: dict[str, Any] = {}

        if yaml_path:
            self.load_yaml(yaml_path)

    def load_yaml(self, yaml_path: str | Path, validate: bool = True) -> None:
        """
        Load YAML configuration from file.

        Parameters
        ----------
        yaml_path : str | Path
            Path to YAML configuration file
        validate : bool, optional
            Whether to validate the YAML structure, by default True

        Raises
        ------
        FileNotFoundError
            If the YAML file doesn't exist
        yaml.YAMLError
            If the YAML file is malformed
        """
        self.yaml_config = self.yaml_loader.load_config(yaml_path, validate=validate)
        logger.info("Loaded YAML configuration from %s", yaml_path)

    def resolve(
        self,
        decorator_config: dict[str, Any] | None = None,
        yaml_section: str | None = None,
        env_overrides: dict[str, Any] | None = None,
        env_prefix: str = "",
        auto_env: bool = False,
        env_keys: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        Resolve configuration with priority: decorator < yaml < env.

        Configuration from higher priority sources overrides lower priority sources.

        Parameters
        ----------
        decorator_config : dict[str, Any] | None, optional
            Configuration from decorator parameters, by default None
        yaml_section : str | None, optional
            Section name in YAML config to use, by default None (uses root)
        env_overrides : dict[str, Any] | None, optional
            Explicit environment variable overrides, by default None
        env_prefix : str, optional
            Prefix for environment variables (e.g., "APP_"), by default ""
        auto_env : bool, optional
            Automatically load from os.environ with prefix, by default False
        env_keys : list[str] | None, optional
            Specific environment variable keys to load, by default None (loads all with prefix)

        Returns
        -------
        dict[str, Any]
            Merged configuration dictionary with priority applied

        Examples
        --------
        >>> resolver = ConfigResolver()
        >>> config = resolver.resolve(
        ...     decorator_config={"host": "localhost", "port": 8000},
        ...     env_overrides={"PORT": "9000"},
        ... )
        >>> print(config["port"])
        9000

        >>> # Auto-load from os.environ with prefix
        >>> config = resolver.resolve(
        ...     decorator_config={"timeout": 30},
        ...     env_prefix="APP_",
        ...     auto_env=True,
        ... )
        """
        # Start with decorator config (lowest priority)
        merged = decorator_config.copy() if decorator_config else {}

        # Merge YAML config (medium priority)
        yaml_data = self._get_yaml_section(yaml_section) if yaml_section else self.yaml_config
        merged = self._deep_merge(merged, yaml_data)

        # Merge environment variables (highest priority)
        env_data = self._get_env_overrides(env_overrides or {}, env_prefix, auto_env, env_keys)
        merged = self._deep_merge(merged, env_data)

        logger.debug("Resolved configuration with %d keys", len(merged))
        return merged

    def resolve_field(
        self,
        field_name: str,
        decorator_value: Any = None,
        yaml_section: str | None = None,
        env_var_name: str | None = None,
        default: Any = None,
    ) -> Any:
        """
        Resolve a single configuration field with priority.

        Priority order: decorator < yaml < env.

        Parameters
        ----------
        field_name : str
            Name of the field to resolve
        decorator_value : Any, optional
            Value from decorator, by default None
        yaml_section : str | None, optional
            YAML section to look in, by default None (uses root)
        env_var_name : str | None, optional
            Environment variable name, by default None (uses field_name.upper())
        default : Any, optional
            Default value if not found in any source, by default None

        Returns
        -------
        Any
            Resolved field value

        Examples
        --------
        >>> resolver = ConfigResolver()
        >>> timeout = resolver.resolve_field(
        ...     "timeout", decorator_value=30, env_var_name="REQUEST_TIMEOUT"
        ... )
        """
        # Start with default/decorator value
        value = decorator_value if decorator_value is not None else default

        # Check YAML config
        yaml_data = self._get_yaml_section(yaml_section) if yaml_section else self.yaml_config
        if field_name in yaml_data:
            value = yaml_data[field_name]

        # Check environment variable (highest priority)
        env_name = env_var_name or field_name.upper()
        env_value = os.getenv(env_name)
        if env_value is not None:
            value = self._convert_env_value(env_value, type(value) if value is not None else str)

        return value

    def _get_yaml_section(self, section: str) -> dict[str, Any]:
        """
        Get a specific section from YAML config.

        Parameters
        ----------
        section : str
            Section name (supports dot notation, e.g., "app.database")

        Returns
        -------
        dict[str, Any]
            Section data or empty dict if not found
        """
        data = self.yaml_config
        for key in section.split("."):
            if isinstance(data, dict) and key in data:
                data = data[key]
            else:
                return {}
        return data if isinstance(data, dict) else {}

    def _get_env_overrides(
        self,
        env_overrides: dict[str, Any],
        prefix: str,
        auto_env: bool = False,
        env_keys: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        Get environment variable overrides.

        Parameters
        ----------
        env_overrides : dict[str, Any]
            Explicit environment overrides
        prefix : str
            Environment variable prefix
        auto_env : bool, optional
            Automatically load from os.environ, by default False
        env_keys : list[str] | None, optional
            Specific keys to load from environment, by default None

        Returns
        -------
        dict[str, Any]
            Environment configuration dictionary
        """
        result: dict[str, Any] = {}

        # Auto-load from os.environ if requested
        if auto_env:
            result = self._load_from_environ(prefix, env_keys)

        # Process explicit overrides (higher priority than auto-loaded)
        for key, value in env_overrides.items():
            # Remove prefix if present
            clean_key = key.removeprefix(prefix).lower()
            result[clean_key] = value

        return result

    def _load_from_environ(
        self, prefix: str = "", env_keys: list[str] | None = None
    ) -> dict[str, Any]:
        """
        Load configuration from os.environ.

        Supports naming conventions:
        - APP_DATABASE_HOST -> database_host (with prefix APP_)
        - DATABASE_URL -> database_url (no prefix)

        Parameters
        ----------
        prefix : str, optional
            Environment variable prefix to filter by, by default ""
        env_keys : list[str] | None, optional
            Specific environment variable keys to load, by default None (loads all)

        Returns
        -------
        dict[str, Any]
            Configuration dictionary from environment variables
        """
        result: dict[str, Any] = {}

        # Determine which environment variables to process
        if env_keys:
            # Process only specified keys
            env_vars = {k: v for k, v in os.environ.items() if k in env_keys}
        elif prefix:
            # Process only variables with the given prefix
            env_vars = {k: v for k, v in os.environ.items() if k.startswith(prefix)}
        else:
            # Process all environment variables (use with caution)
            env_vars = dict(os.environ)

        for env_key, env_value in env_vars.items():
            # Remove prefix and convert to lowercase
            clean_key = env_key.removeprefix(prefix).lower()

            # Convert underscores to nested dictionary structure
            if "__" in clean_key:
                # Support double underscore for nested config
                # e.g., APP_DATABASE__HOST -> {"database": {"host": value}}
                self._set_nested_value(result, clean_key.split("__"), env_value)
            else:
                # Simple key-value
                result[clean_key] = env_value

        return result

    def _set_nested_value(self, target: dict[str, Any], keys: list[str], value: Any) -> None:
        """
        Set a nested value in a dictionary using a list of keys.

        Parameters
        ----------
        target : dict[str, Any]
            Target dictionary to modify
        keys : list[str]
            List of keys representing the path
        value : Any
            Value to set
        """
        current = target
        for key in keys[:-1]:
            if key not in current:
                current[key] = {}
            elif not isinstance(current[key], dict):
                # If the intermediate value is not a dict, convert it
                current[key] = {}
            current = current[key]
        current[keys[-1]] = value

    def _deep_merge(self, base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
        """
        Deep merge two dictionaries with override priority.

        Parameters
        ----------
        base : dict[str, Any]
            Base configuration dictionary
        override : dict[str, Any]
            Override configuration dictionary (higher priority)

        Returns
        -------
        dict[str, Any]
            Merged dictionary with override values taking precedence
        """
        result = base.copy()

        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                # Recursively merge nested dictionaries
                result[key] = self._deep_merge(result[key], value)
            else:
                # Override value
                result[key] = value

        return result

    def _convert_env_value(self, value: str, target_type: type) -> Any:
        """
        Convert environment variable string to target type.

        Parameters
        ----------
        value : str
            Environment variable value
        target_type : type
            Target type to convert to

        Returns
        -------
        Any
            Converted value
        """
        if target_type is bool:
            return value.lower() in ("true", "1", "yes", "on")
        if target_type is int:
            return int(value)
        if target_type is float:
            return float(value)
        return value

    def get_model_config(
        self,
        model_name: str,
        decorator_config: dict[str, Any] | None = None,
        env_prefix: str = "",
    ) -> dict[str, Any]:
        """
        Get configuration for a specific model with priority resolution.

        Resolves model configuration from multiple sources:
        1. Decorator config (lowest priority)
        2. YAML config under models.{model_name} (medium priority)
        3. Environment variables (highest priority)

        Parameters
        ----------
        model_name : str
            Name of the model (e.g., "Article", "User")
        decorator_config : dict[str, Any] | None, optional
            Configuration from @crud_model decorator, by default None
        env_prefix : str, optional
            Prefix for environment variables (e.g., "ARTICLE_"), by default ""

        Returns
        -------
        dict[str, Any]
            Resolved model configuration

        Examples
        --------
        >>> resolver = ConfigResolver(yaml_path="config/models.yaml")
        >>> article_config = resolver.get_model_config(
        ...     "Article", decorator_config={"soft_delete": True, "admin_ui": False}
        ... )
        >>> print(article_config["soft_delete"])
        True

        >>> # With environment override
        >>> os.environ["ARTICLE_ADMIN_UI"] = "true"
        >>> article_config = resolver.get_model_config(
        ...     "Article", decorator_config={"admin_ui": False}, env_prefix="ARTICLE_"
        ... )
        >>> print(article_config["admin_ui"])
        True
        """
        # Start with decorator config
        merged = decorator_config.copy() if decorator_config else {}

        # Merge YAML config from models section
        if "models" in self.yaml_config and isinstance(self.yaml_config["models"], dict):
            model_yaml_config = self.yaml_config["models"].get(model_name, {})

            # Convert ModelConfig to dict if needed
            if hasattr(model_yaml_config, "model_dump"):
                model_yaml_config = model_yaml_config.model_dump(exclude_none=True)
            elif not isinstance(model_yaml_config, dict):
                model_yaml_config = {}

            merged = self._deep_merge(merged, model_yaml_config)

        # Merge environment variables
        is_auto_env = bool(env_prefix)
        env_data = self._get_env_overrides({}, env_prefix, auto_env=is_auto_env)
        merged = self._deep_merge(merged, env_data)

        logger.debug("Resolved config for model '%s' with %d keys", model_name, len(merged))
        return merged

    def get_all_model_configs(self) -> dict[str, dict[str, Any]]:
        """
        Get all model configurations from YAML.

        Returns
        -------
        dict[str, dict[str, Any]]
            Dictionary mapping model names to their configurations

        Examples
        --------
        >>> resolver = ConfigResolver(yaml_path="config/models.yaml")
        >>> all_configs = resolver.get_all_model_configs()
        >>> print(list(all_configs.keys()))
        ['Article', 'User', 'Book']
        """
        if "models" not in self.yaml_config:
            return {}

        models = self.yaml_config["models"]
        if not isinstance(models, dict):
            return {}

        result = {}
        for model_name, model_config in models.items():
            # Convert ModelConfig to dict if needed
            if hasattr(model_config, "model_dump"):
                result[model_name] = model_config.model_dump(exclude_none=True)
            elif isinstance(model_config, dict):
                result[model_name] = model_config
            else:
                result[model_name] = {}

        return result

    def has_model_config(self, model_name: str) -> bool:
        """
        Check if a model has configuration in YAML.

        Parameters
        ----------
        model_name : str
            Name of the model to check

        Returns
        -------
        bool
            True if model has YAML configuration, False otherwise

        Examples
        --------
        >>> resolver = ConfigResolver(yaml_path="config/models.yaml")
        >>> resolver.has_model_config("Article")
        True
        >>> resolver.has_model_config("NonExistent")
        False
        """
        if "models" not in self.yaml_config:
            return False

        models = self.yaml_config["models"]
        if not isinstance(models, dict):
            return False

        return model_name in models

    def get_priority_info(
        self,
        field_name: str,
        decorator_value: Any = None,
        yaml_section: str | None = None,
        env_var_name: str | None = None,
    ) -> dict[str, Any]:
        """
        Get information about which source provided a field's value.

        Useful for debugging and understanding configuration resolution.

        Parameters
        ----------
        field_name : str
            Name of the field
        decorator_value : Any, optional
            Value from decorator, by default None
        yaml_section : str | None, optional
            YAML section to check, by default None
        env_var_name : str | None, optional
            Environment variable name, by default None

        Returns
        -------
        dict[str, Any]
            Priority information including source and value at each level

        Examples
        --------
        >>> resolver = ConfigResolver(yaml_path="config.yaml")
        >>> info = resolver.get_priority_info("timeout", decorator_value=30)
        >>> print(info["source"])
        'yaml'
        >>> print(info["values"])
        {'decorator': 30, 'yaml': 60, 'env': None}
        """
        yaml_data = self._get_yaml_section(yaml_section) if yaml_section else self.yaml_config
        yaml_value = yaml_data.get(field_name)

        env_name = env_var_name or field_name.upper()
        env_value = os.getenv(env_name)

        # Determine source
        if env_value is not None:
            source = ConfigPriority.ENV
            value_type = (
                type(yaml_value or decorator_value) if yaml_value or decorator_value else str
            )
            final_value = self._convert_env_value(env_value, value_type)
        elif yaml_value is not None:
            source = ConfigPriority.YAML
            final_value = yaml_value
        else:
            source = ConfigPriority.DECORATOR
            final_value = decorator_value

        return {
            "field": field_name,
            "source": source.name.lower(),
            "final_value": final_value,
            "values": {
                "decorator": decorator_value,
                "yaml": yaml_value,
                "env": env_value,
            },
        }
