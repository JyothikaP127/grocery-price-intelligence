from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = ""
    test_database_url: str = ""
    app_env: str = "local"
    cors_origins: str = "http://localhost:5173"
    anthropic_api_key: str = ""

    # Auth (Phase 2)
    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 30
    refresh_cookie_name: str = "refresh_token"
    refresh_cookie_path: str = "/auth"

    # Agricultural data ingestion (Phase 6B). Keyless public API — no secret
    # to manage here, just the base URL.
    mandi_api_base_url: str = "https://mandi-api.onrender.com"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
