"""App settings, read from the project-root .env file (git-ignored)."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_path: str = "data/sixth_man.db"
    backend_port: int = 8000
    frontend_port: int = 5173

    yahoo_client_id: str = ""
    yahoo_client_secret: str = ""
    yahoo_league_key: str = ""

    @property
    def database_url(self) -> str:
        path = Path(self.database_path)
        if not path.is_absolute():
            path = PROJECT_ROOT / path
        return f"sqlite:///{path}"


settings = Settings()
