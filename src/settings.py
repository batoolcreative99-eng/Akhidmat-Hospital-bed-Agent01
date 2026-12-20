"""All configuration lives here, loaded from the .env file."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_api_key: str
    llm_model: str = "openai/gpt-oss-20b"
    excel_path: str = "hospital_beds.xlsx"


@lru_cache
def get_settings() -> Settings:
    return Settings()
