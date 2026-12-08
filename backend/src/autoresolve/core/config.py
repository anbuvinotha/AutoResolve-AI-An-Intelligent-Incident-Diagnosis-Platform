"""Application configuration loaded from environment variables.

Secrets must never be hardcoded. See repository `.env.example`.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the API process."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    app_name: str = "AutoResolve AI API"
    app_env: str = Field(default="local", alias="APP_ENV")
    app_debug: bool = Field(default=False, alias="APP_DEBUG")
    api_prefix: str = Field(default="/api/v1", alias="API_PREFIX")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    metrics_enabled: bool = Field(default=True, alias="METRICS_ENABLED")
    health_check_databricks: bool = Field(default=False, alias="HEALTH_CHECK_DATABRICKS")

    mlflow_backend: str = Field(default="auto", alias="MLFLOW_BACKEND")
    mlflow_tracking_uri: str | None = Field(default=None, alias="MLFLOW_TRACKING_URI")
    mlflow_experiment_name: str = Field(
        default="autoresolve-diagnosis", alias="MLFLOW_EXPERIMENT_NAME"
    )
    mlflow_registered_model: str = Field(
        default="autoresolve-diagnosis", alias="MLFLOW_REGISTERED_MODEL"
    )
    diagnosis_prompt_version: str = Field(
        default="diagnosis-prompt-v1", alias="DIAGNOSIS_PROMPT_VERSION"
    )

    database_url: str = Field(
        default="postgresql+psycopg://autoresolve:autoresolve@localhost:5432/autoresolve",
        alias="DATABASE_URL",
    )

    jwt_secret_key: str = Field(default="CHANGE_ME_IN_PRODUCTION", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(
        default=30, alias="JWT_ACCESS_TOKEN_EXPIRE_MINUTES"
    )
    jwt_refresh_token_expire_days: int = Field(default=7, alias="JWT_REFRESH_TOKEN_EXPIRE_DAYS")

    cors_origins: str = Field(default="http://localhost:5173", alias="CORS_ORIGINS")

    databricks_host: str | None = Field(default=None, alias="DATABRICKS_HOST")
    databricks_token: str | None = Field(default=None, alias="DATABRICKS_TOKEN")
    databricks_warehouse_id: str | None = Field(default=None, alias="DATABRICKS_WAREHOUSE_ID")
    databricks_http_path: str | None = Field(default=None, alias="DATABRICKS_HTTP_PATH")
    databricks_catalog: str = Field(default="autoresolve_dev", alias="DATABRICKS_CATALOG")
    databricks_env: str = Field(default="dev", alias="DATABRICKS_ENV")

    diagnosis_max_workers: int = Field(default=4, alias="DIAGNOSIS_MAX_WORKERS")
    incident_correlation_window_minutes: int = Field(
        default=15, alias="INCIDENT_CORRELATION_WINDOW_MINUTES"
    )

    llm_backend: str = Field(default="auto", alias="LLM_BACKEND")
    llm_endpoint_url: str | None = Field(default=None, alias="LLM_ENDPOINT_URL")
    llm_model_version: str = Field(default="offline-heuristic-v1", alias="LLM_MODEL_VERSION")
    llm_timeout_seconds: float = Field(default=60.0, alias="LLM_TIMEOUT_SECONDS")
    llm_max_tokens: int = Field(default=1024, alias="LLM_MAX_TOKENS")
    llm_temperature: float = Field(default=0.1, alias="LLM_TEMPERATURE")

    persistence_backend: str = Field(default="auto", alias="PERSISTENCE_BACKEND")
    incident_backend: str = Field(default="auto", alias="INCIDENT_BACKEND")
    vector_backend: str = Field(default="auto", alias="VECTOR_BACKEND")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""

    return Settings()
