"""App settings, read from the project-root .env file (git-ignored)."""

from datetime import date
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

    # NBA season to show, e.g. "2026-27". Empty means: work it out from today's date.
    nba_season: str = ""

    # League shape. Z-scores compare players with the top (teams x roster spots).
    # Until the Yahoo sync (phase 3) reads the real roster size, Yahoo's default 13 is used.
    league_teams: int = 14
    roster_size: int = 13

    yahoo_client_id: str = ""
    yahoo_client_secret: str = ""
    yahoo_league_key: str = ""

    @property
    def database_file(self) -> Path:
        path = Path(self.database_path)
        return path if path.is_absolute() else PROJECT_ROOT / path

    @property
    def database_url(self) -> str:
        return f"sqlite:///{self.database_file}"

    @property
    def pool_size(self) -> int:
        return self.league_teams * self.roster_size

    @property
    def current_season(self) -> str:
        return self.nba_season or season_for_date(date.today())


def season_for_date(day: date) -> str:
    """NBA seasons start in October: Dec 2026 -> "2026-27", Mar 2027 -> "2026-27"."""
    start_year = day.year if day.month >= 10 else day.year - 1
    return f"{start_year}-{(start_year + 1) % 100:02d}"


settings = Settings()
