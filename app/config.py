"""Application configuration settings."""

import os
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    database_url: str = Field(
        default="postgresql+psycopg://postgres:password@localhost:5432/trades",
        env="DATABASE_URL",
        description="PostgreSQL database URL"
    )

    # Application
    app_env: str = Field(default="dev", env="APP_ENV", description="Application environment")
    log_level: str = Field(default="INFO", env="LOG_LEVEL", description="Logging level")
    secret_key: str = Field(
        default="your-secret-key-here-change-in-production",
        env="SECRET_KEY",
        description="Secret key for JWT tokens"
    )
    debug: bool = Field(default=True, env="DEBUG", description="Debug mode")
    reload: bool = Field(default=True, env="RELOAD", description="Auto-reload on changes")

    # API
    allowed_origins: str = Field(
        default="*",
        env="ALLOWED_ORIGINS",
        description="CORS allowed origins"
    )
    api_v1_str: str = Field(default="/api/v1", env="API_V1_STR", description="API v1 prefix")

    # File Upload
    max_file_size_mb: int = Field(
        default=100,
        env="MAX_FILE_SIZE_MB",
        description="Maximum file size in MB"
    )
    upload_dir: str = Field(
        default="./data/uploads",
        env="UPLOAD_DIR",
        description="Directory for uploaded files"
    )
    export_dir: str = Field(
        default="./data/exports",
        env="EXPORT_DIR",
        description="Directory for exported files"
    )

    # Prefect
    prefect_api_url: Optional[str] = Field(
        default=None,
        env="PREFECT_API_URL",
        description="Prefect API URL"
    )
    prefect_api_key: Optional[str] = Field(
        default=None,
        env="PREFECT_API_KEY",
        description="Prefect API key"
    )

    # Redis (Optional)
    redis_url: Optional[str] = Field(
        default=None,
        env="REDIS_URL",
        description="Redis URL for caching"
    )

    # Email (Optional)
    smtp_host: Optional[str] = Field(default=None, env="SMTP_HOST", description="SMTP host")
    smtp_port: Optional[int] = Field(default=None, env="SMTP_PORT", description="SMTP port")
    smtp_username: Optional[str] = Field(
        default=None, env="SMTP_USERNAME", description="SMTP username"
    )
    smtp_password: Optional[str] = Field(
        default=None, env="SMTP_PASSWORD", description="SMTP password"
    )
    smtp_tls: bool = Field(default=True, env="SMTP_TLS", description="Use SMTP TLS")

    # Monitoring
    enable_metrics: bool = Field(
        default=True,
        env="ENABLE_METRICS",
        description="Enable metrics collection"
    )
    metrics_port: int = Field(
        default=9090,
        env="METRICS_PORT",
        description="Metrics server port"
    )

    class Config:
        """Pydantic configuration."""

        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

    @property
    def allowed_origins_list(self) -> List[str]:
        """Get allowed origins as a list."""
        if isinstance(self.allowed_origins, str):
            return [origin.strip() for origin in self.allowed_origins.split(",")]
        return self.allowed_origins

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.app_env.lower() == "prod"

    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.app_env.lower() == "dev"

    @property
    def max_file_size_bytes(self) -> int:
        """Get maximum file size in bytes."""
        return self.max_file_size_mb * 1024 * 1024


# Global settings instance
settings = Settings()

