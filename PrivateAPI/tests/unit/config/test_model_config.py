"""
Unit tests for model configuration resolution (YAML + ConfigResolver).

Tests the integration between YAMLConfigLoader and ConfigResolver
according to CDC specifications.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
import yaml

from app.config.resolver import ConfigResolver
from app.config.yaml_loader import (
    ModelAuthConfig,
    ModelConfig,
    ModelFieldVisibilityConfig,
    ModelRateLimitConfig,
    YAMLConfigLoader,
    YAMLConfigSchema,
)


class TestYAMLConfigSchema:
    """Test YAML configuration schema validation."""

    def test_schema_with_models_section(self) -> None:
        """Test that schema validates models section correctly."""
        config_data = {
            "models": {
                "Article": {
                    "table_name": "articles",
                    "soft_delete": True,
                    "admin_ui": False,
                }
            }
        }

        schema = YAMLConfigSchema(**config_data)
        assert schema.models is not None
        assert "Article" in schema.models
        assert isinstance(schema.models["Article"], ModelConfig)

    def test_schema_with_all_sections(self) -> None:
        """Test schema with all configuration sections."""
        config_data = {
            "app": {"name": "kifekwa", "debug": False},
            "database": {"url": "mongodb://localhost:27017"},
            "security": {"jwt_secret": "test"},
            "models": {
                "User": {
                    "table_name": "users",
                    "soft_delete": False,
                }
            },
            "custom": {"feature_flags": {"new_feature": True}},
        }

        schema = YAMLConfigSchema(**config_data)
        assert schema.app is not None
        assert schema.database is not None
        assert schema.security is not None
        assert schema.models is not None
        assert schema.custom is not None

    def test_empty_models_section_raises_error(self) -> None:
        """Test that empty models section raises validation error."""
        config_data = {"models": {}}

        with pytest.raises(ValueError, match="Models section cannot be empty"):
            YAMLConfigSchema(**config_data)


class TestModelConfig:
    """Test ModelConfig schema validation."""

    def test_model_config_basic(self) -> None:
        """Test basic model configuration."""
        config = ModelConfig(
            table_name="articles",
            soft_delete=True,
            admin_ui=False,
        )

        assert config.table_name == "articles"
        assert config.soft_delete is True
        assert config.admin_ui is False

    def test_model_config_with_auth(self) -> None:
        """Test model config with authentication settings."""
        config = ModelConfig(
            auth={"get_all": "public", "create": "users", "update": "owner", "delete": "admin"}
        )

        assert isinstance(config.auth, ModelAuthConfig)
        assert config.auth.get_all == "public"
        assert config.auth.create == "users"
        assert config.auth.update == "owner"
        assert config.auth.delete == "admin"

    def test_model_config_with_field_visibility(self) -> None:
        """Test model config with field visibility."""
        config = ModelConfig(
            field_visibility={
                "public": ["title", "slug"],
                "users": ["content"],
                "owner": ["draft"],
                "admin": ["internal_notes"],
            }
        )

        assert isinstance(config.field_visibility, ModelFieldVisibilityConfig)
        assert config.field_visibility.public == ["title", "slug"]
        assert config.field_visibility.users == ["content"]

    def test_model_config_with_rate_limit(self) -> None:
        """Test model config with rate limiting."""
        config = ModelConfig(
            rate_limit={"get_all": "100/hour", "create": "10/minute", "delete": "5/minute"}
        )

        assert isinstance(config.rate_limit, ModelRateLimitConfig)
        assert config.rate_limit.get_all == "100/hour"
        assert config.rate_limit.create == "10/minute"


class TestYAMLConfigLoader:
    """Test YAML configuration loader."""

    def test_load_config_with_models(self, tmp_path: Path) -> None:
        """Test loading YAML config with models section."""
        config_data = {
            "models": {
                "Article": {
                    "table_name": "articles",
                    "soft_delete": True,
                    "auth": {"get_all": "public", "create": "users"},
                }
            }
        }

        config_file = tmp_path / "config.yaml"
        with config_file.open("w") as f:
            yaml.safe_dump(config_data, f)

        loader = YAMLConfigLoader()
        loaded = loader.load_config(config_file)

        assert "models" in loaded
        assert "Article" in loaded["models"]
        assert loaded["models"]["Article"]["table_name"] == "articles"

    def test_load_multiple_configs_merge(self, tmp_path: Path) -> None:
        """Test merging multiple YAML config files."""
        base_config = {
            "models": {
                "Article": {"table_name": "articles", "soft_delete": True, "admin_ui": False}
            }
        }

        override_config = {"models": {"Article": {"admin_ui": True}}}

        base_file = tmp_path / "base.yaml"
        with base_file.open("w") as f:
            yaml.safe_dump(base_config, f)

        override_file = tmp_path / "override.yaml"
        with override_file.open("w") as f:
            yaml.safe_dump(override_config, f)

        loader = YAMLConfigLoader()
        merged = loader.load_multiple([base_file, override_file])

        assert merged["models"]["Article"]["table_name"] == "articles"
        assert merged["models"]["Article"]["soft_delete"] is True
        assert merged["models"]["Article"]["admin_ui"] is True  # Overridden


class TestConfigResolver:
    """Test configuration resolver with model configs."""

    def test_get_model_config_decorator_only(self) -> None:
        """Test getting model config from decorator only (no YAML)."""
        resolver = ConfigResolver()
        decorator_config = {"soft_delete": True, "admin_ui": False}

        result = resolver.get_model_config("Article", decorator_config=decorator_config)

        assert result["soft_delete"] is True
        assert result["admin_ui"] is False

    def test_get_model_config_yaml_override(self, tmp_path: Path) -> None:
        """Test that YAML config overrides decorator config."""
        config_data = {
            "models": {
                "Article": {
                    "admin_ui": True,  # Override decorator
                    "searchable": True,  # New field
                }
            }
        }

        config_file = tmp_path / "config.yaml"
        with config_file.open("w") as f:
            yaml.safe_dump(config_data, f)

        resolver = ConfigResolver(yaml_path=config_file)
        decorator_config = {"soft_delete": True, "admin_ui": False}

        result = resolver.get_model_config("Article", decorator_config=decorator_config)

        assert result["soft_delete"] is True  # From decorator
        assert result["admin_ui"] is True  # Overridden by YAML
        assert result["searchable"] is True  # Added by YAML

    def test_get_model_config_env_override(self, tmp_path: Path) -> None:
        """Test that environment variables override YAML."""
        config_data = {"models": {"Article": {"admin_ui": True, "soft_delete": True}}}

        config_file = tmp_path / "config.yaml"
        with config_file.open("w") as f:
            yaml.safe_dump(config_data, f)

        # Set environment variable
        os.environ["ARTICLE_ADMIN_UI"] = "false"

        try:
            resolver = ConfigResolver(yaml_path=config_file)
            decorator_config = {"soft_delete": False}

            result = resolver.get_model_config(
                "Article", decorator_config=decorator_config, env_prefix="ARTICLE_"
            )

            # ENV has highest priority
            assert result["admin_ui"] == "false"  # From ENV
            assert result["soft_delete"] is True  # From YAML (overrides decorator)
        finally:
            del os.environ["ARTICLE_ADMIN_UI"]

    def test_get_all_model_configs(self, tmp_path: Path) -> None:
        """Test retrieving all model configurations."""
        config_data = {
            "models": {
                "Article": {"table_name": "articles", "soft_delete": True},
                "User": {"table_name": "users", "soft_delete": False},
                "Book": {"table_name": "books"},
            }
        }

        config_file = tmp_path / "config.yaml"
        with config_file.open("w") as f:
            yaml.safe_dump(config_data, f)

        resolver = ConfigResolver(yaml_path=config_file)
        all_configs = resolver.get_all_model_configs()

        assert len(all_configs) == 3
        assert "Article" in all_configs
        assert "User" in all_configs
        assert "Book" in all_configs
        assert all_configs["Article"]["table_name"] == "articles"

    def test_has_model_config(self, tmp_path: Path) -> None:
        """Test checking if model has configuration."""
        config_data = {"models": {"Article": {"table_name": "articles"}}}

        config_file = tmp_path / "config.yaml"
        with config_file.open("w") as f:
            yaml.safe_dump(config_data, f)

        resolver = ConfigResolver(yaml_path=config_file)

        assert resolver.has_model_config("Article") is True
        assert resolver.has_model_config("NonExistent") is False

    def test_priority_hierarchy_complete(self, tmp_path: Path) -> None:
        """Test complete priority hierarchy: decorator < yaml < env."""
        config_data = {
            "models": {
                "Article": {
                    "soft_delete": True,  # YAML value
                    "admin_ui": True,  # Will be overridden by ENV
                    "searchable": False,  # YAML value
                }
            }
        }

        config_file = tmp_path / "config.yaml"
        with config_file.open("w") as f:
            yaml.safe_dump(config_data, f)

        # Set environment variable (highest priority)
        os.environ["ARTICLE_ADMIN_UI"] = "false"

        try:
            resolver = ConfigResolver(yaml_path=config_file)
            decorator_config = {
                "soft_delete": False,  # Lowest priority (will be overridden)
                "admin_ui": False,  # Lowest priority (will be overridden by ENV)
                "rate_limit": "10/min",  # Only in decorator
            }

            result = resolver.get_model_config(
                "Article", decorator_config=decorator_config, env_prefix="ARTICLE_"
            )

            # Verify priority: decorator < yaml < env
            assert result["soft_delete"] is True  # YAML overrides decorator
            assert result["admin_ui"] == "false"  # ENV overrides YAML
            assert result["searchable"] is False  # From YAML (not in decorator)
            assert result["rate_limit"] == "10/min"  # From decorator (not overridden)
        finally:
            del os.environ["ARTICLE_ADMIN_UI"]


class TestCDCCompliance:
    """Test compliance with CDC specifications."""

    def test_cdc_example_article_config(self, tmp_path: Path) -> None:
        """Test CDC example configuration for Article model."""
        # Example from CDC Section 2.2.3
        config_data = {
            "models": {
                "Article": {
                    "auth": {"create": "admin", "delete": "admin"},
                    "rate_limit": {"create": "5/minute"},
                    "admin_ui": True,
                    "field_visibility": {
                        "public": ["title", "slug"],
                        "users": ["content"],
                        "owner": ["draft", "notes"],
                    },
                }
            }
        }

        config_file = tmp_path / "config.yaml"
        with config_file.open("w") as f:
            yaml.safe_dump(config_data, f)

        resolver = ConfigResolver(yaml_path=config_file)
        article_config = resolver.get_model_config("Article")

        assert article_config["auth"]["create"] == "admin"
        assert article_config["auth"]["delete"] == "admin"
        assert article_config["rate_limit"]["create"] == "5/minute"
        assert article_config["admin_ui"] is True
        assert article_config["field_visibility"]["public"] == ["title", "slug"]

    def test_cdc_file_organization_per_model(self, tmp_path: Path) -> None:
        """Test CDC file organization: one file per model."""
        # Create config/models/ directory structure
        models_dir = tmp_path / "config" / "models"
        models_dir.mkdir(parents=True)

        # Article config file
        article_config = {"models": {"Article": {"table_name": "articles", "soft_delete": True}}}
        article_file = models_dir / "article.yaml"
        with article_file.open("w") as f:
            yaml.safe_dump(article_config, f)

        # User config file
        user_config = {"models": {"User": {"table_name": "users", "soft_delete": False}}}
        user_file = models_dir / "user.yaml"
        with user_file.open("w") as f:
            yaml.safe_dump(user_config, f)

        # Load and merge both files
        loader = YAMLConfigLoader()
        merged = loader.load_multiple([article_file, user_file])

        assert "models" in merged
        assert "Article" in merged["models"]
        assert "User" in merged["models"]
        assert merged["models"]["Article"]["soft_delete"] is True
        assert merged["models"]["User"]["soft_delete"] is False
