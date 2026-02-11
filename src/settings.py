"""Application configuration loaded from environment."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).parent.parent


class Settings(BaseSettings):
    """Application settings. Loaded from .env file."""

    # PostgreSQL
    POSTGRES_DB: str
    POSTGRES_DB_PORT: int
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_HOST: str

    # Art Institute of Chicago API (optional, has defaults)
    ARTIC_API_BASE_URL: str = "https://api.artic.edu/api/v1"
    ARTIC_API_FIELDS: str = "id,title,description,artist_display,date_display"
    ARTIC_USER_AGENT: str = "Travel-Planner (travel-planner@example.com)"

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@"
            f"{self.POSTGRES_HOST}:{self.POSTGRES_DB_PORT}/{self.POSTGRES_DB}"
        )


settings = Settings()
