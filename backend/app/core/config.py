from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Loan Underwriting & Lender Matching"
    database_url: str = "sqlite:///./dev.db"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    use_hatchet: bool = False
    seed_lenders_on_startup: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()
