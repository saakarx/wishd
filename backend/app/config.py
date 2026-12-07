from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    env: str = "dev"
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db: str = "wishd"

    jwt_secret: str = "change-me"
    access_ttl_minutes: int = 60
    refresh_ttl_days: int = 60

    google_client_ids: str = ""
    apple_audiences: str = ""

    cloudinary_cloud_name: str = ""
    cloudinary_api_key: str = ""
    cloudinary_api_secret: str = ""

    public_web_url: str = "http://localhost:5173"
    cors_origins: str = "http://localhost:5173"
    exchange_api_url: str = "https://open.er-api.com/v6/latest/USD"

    @property
    def google_ids(self) -> list[str]:
        return [x.strip() for x in self.google_client_ids.split(",") if x.strip()]

    @property
    def apple_ids(self) -> list[str]:
        return [x.strip() for x in self.apple_audiences.split(",") if x.strip()]

    @property
    def cors_list(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

    @property
    def cloudinary_ready(self) -> bool:
        return bool(self.cloudinary_cloud_name and self.cloudinary_api_key and self.cloudinary_api_secret)


@lru_cache
def get_settings() -> Settings:
    return Settings()
