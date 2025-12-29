"""Configuration management for thesis validator."""

import logging
import os
from functools import lru_cache
from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Anthropic API Configuration
    anthropic_api_key: str = Field(
        ..., description="Anthropic API key for Claude access"
    )
    anthropic_model: str = Field(
        default="claude-sonnet-4-20250514",
        description="Claude model to use",
    )

    # Analysis Configuration
    max_chain_depth: int = Field(
        default=2, ge=0, le=2, description="Maximum depth for citation tracing (0-2)"
    )
    sources_per_level: int = Field(
        default=5, ge=1, le=20, description="Max sources to trace per level"
    )
    cache_ttl: int = Field(
        default=3600, ge=0, description="Cache TTL in seconds (0=no cache)"
    )

    # Mode B Configuration
    default_num_documents: int = Field(
        default=10, ge=1, le=50, description="Default number of documents to find in Mode B"
    )
    search_recency_months: int = Field(
        default=6, ge=1, le=24, description="How many months back to search"
    )

    # Logging Configuration
    log_level: str = Field(
        default="INFO", description="Logging level (DEBUG, INFO, WARNING, ERROR)"
    )

    # HTTP Configuration
    request_timeout: int = Field(
        default=30, ge=5, le=120, description="HTTP request timeout in seconds"
    )
    max_retries: int = Field(
        default=3, ge=0, le=10, description="Maximum number of retries for failed requests"
    )
    user_agent: str = Field(
        default="ThesisValidator/0.1.0 (Investment Analysis Tool)",
        description="User agent for HTTP requests",
    )

    # LLM Configuration
    llm_max_tokens: int = Field(
        default=4096, ge=256, le=8192, description="Maximum tokens for LLM responses"
    )
    llm_temperature: float = Field(
        default=0.0, ge=0.0, le=1.0, description="LLM temperature (0=deterministic)"
    )

    # Cache Configuration
    enable_persistent_cache: bool = Field(
        default=False, description="Enable persistent cache (SQLite)"
    )
    cache_dir: str = Field(
        default="./cache", description="Directory for cache files"
    )

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level is recognized."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(f"log_level must be one of {valid_levels}")
        return v_upper

    def configure_logging(self) -> None:
        """Configure logging based on settings."""
        logging.basicConfig(
            level=getattr(logging, self.log_level),
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

    def ensure_cache_dir(self) -> None:
        """Ensure cache directory exists."""
        if self.enable_persistent_cache:
            os.makedirs(self.cache_dir, exist_ok=True)


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance.

    Returns:
        Settings instance loaded from environment

    Raises:
        ConfigurationError: If required settings are missing or invalid
    """
    try:
        settings = Settings()  # type: ignore[call-arg]
        settings.configure_logging()
        settings.ensure_cache_dir()
        return settings
    except Exception as e:
        from thesis_validator.core.exceptions import ConfigurationError

        raise ConfigurationError(f"Failed to load settings: {e}") from e


def override_settings(**kwargs: any) -> Settings:
    """Create settings with specific overrides (useful for testing).

    Args:
        **kwargs: Setting overrides

    Returns:
        Settings instance with overrides
    """
    # Get current environment values
    env_values = {}
    for field_name in Settings.model_fields.keys():
        env_val = os.getenv(field_name.upper())
        if env_val is not None:
            env_values[field_name] = env_val

    # Merge with overrides
    env_values.update(kwargs)

    # Create settings
    return Settings(**env_values)  # type: ignore[arg-type]
