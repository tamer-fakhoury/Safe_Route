from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "Safe-Route API"
    debug: bool = False
    database_url: str = "postgresql+asyncpg://saferoute:saferoute@localhost:5432/saferoute"
    redis_url: str = "redis://localhost:6379/0"
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440
    fcm_server_key: str = ""
    geofence_radius_meters: int = 500
    cors_origins: list[str] = ["*"]
    api_v1_prefix: str = "/api/v1"
    osrm_base_url: str = "http://osrm:5000"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
