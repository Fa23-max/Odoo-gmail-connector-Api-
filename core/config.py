from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(default="Odoo Gmail Relay", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")
    app_base_url: str = Field(default="http://localhost:8000", alias="APP_BASE_URL")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    google_client_id: str = Field(alias="GOOGLE_CLIENT_ID")
    google_client_secret: str = Field(alias="GOOGLE_CLIENT_SECRET")
    google_project_id: str = Field(alias="GOOGLE_PROJECT_ID")
    google_pubsub_topic: str = Field(alias="GOOGLE_PUBSUB_TOPIC")
    google_oauth_redirect_uri: str = Field(alias="GOOGLE_OAUTH_REDIRECT_URI")
    google_oauth_scopes: str = Field(alias="GOOGLE_OAUTH_SCOPES")

    token_store_backend: str = Field(default="memory", alias="TOKEN_STORE_BACKEND")
    redis_url: str | None = Field(default=None, alias="REDIS_URL")

    odoo_url: str = Field(alias="ODOO_URL")
    odoo_db: str = Field(alias="ODOO_DB")
    odoo_username: str = Field(alias="ODOO_USERNAME")
    odoo_password: str = Field(alias="ODOO_PASSWORD")
    odoo_api_key: str = Field(alias="ODOO_API_KEY")

    gmail_watch_label_ids: str = Field(default="INBOX", alias="GMAIL_WATCH_LABEL_IDS")

    @property
    def google_scopes(self) -> list[str]:
        return [scope.strip() for scope in self.google_oauth_scopes.split(",") if scope.strip()]

    @property
    def watch_label_ids(self) -> list[str]:
        return [label.strip() for label in self.gmail_watch_label_ids.split(",") if label.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
