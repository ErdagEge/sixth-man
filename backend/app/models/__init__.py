"""SQLAlchemy tables."""

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Player(Base):
    """One NBA player, keyed by the NBA.com person id."""

    __tablename__ = "players"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    first_name: Mapped[str] = mapped_column(String(64))
    last_name: Mapped[str] = mapped_column(String(64))
    full_name: Mapped[str] = mapped_column(String(128))
    team_id: Mapped[int | None] = mapped_column(Integer)
    team_abbr: Mapped[str | None] = mapped_column(String(8))
    # NBA.com position: G, F, C, G-F, F-G, F-C or C-F. Yahoo eligibility comes in phase 3.
    position: Mapped[str | None] = mapped_column(String(8))
    jersey: Mapped[str | None] = mapped_column(String(8))
    updated_at: Mapped[datetime] = mapped_column(DateTime)


class PlayerGameLog(Base):
    """One player's box score line for one game."""

    __tablename__ = "player_game_logs"

    player_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    game_id: Mapped[str] = mapped_column(String(16), primary_key=True)
    season: Mapped[str] = mapped_column(String(8))
    game_date: Mapped[date] = mapped_column(Date)
    team_id: Mapped[int] = mapped_column(Integer)
    team_abbr: Mapped[str] = mapped_column(String(8))
    opponent_abbr: Mapped[str] = mapped_column(String(8))
    is_home: Mapped[bool]
    matchup: Mapped[str] = mapped_column(String(16))
    wl: Mapped[str | None] = mapped_column(String(1))
    min: Mapped[float] = mapped_column(Float)
    fgm: Mapped[int]
    fga: Mapped[int]
    fg3m: Mapped[int]
    fg3a: Mapped[int]
    ftm: Mapped[int]
    fta: Mapped[int]
    oreb: Mapped[int]
    dreb: Mapped[int]
    reb: Mapped[int]
    ast: Mapped[int]
    stl: Mapped[int]
    blk: Mapped[int]
    tov: Mapped[int]
    pf: Mapped[int]
    pts: Mapped[int]
    plus_minus: Mapped[int]

    __table_args__ = (
        Index("ix_game_logs_season_date", "season", "game_date"),
        Index("ix_game_logs_player", "player_id"),
    )


class IngestRun(Base):
    """A log entry for each data refresh, successful or not."""

    __tablename__ = "ingest_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(16))  # "nba" now, "yahoo" from phase 3
    season: Mapped[str] = mapped_column(String(8))
    status: Mapped[str] = mapped_column(String(16))  # running | success | failed
    started_at: Mapped[datetime] = mapped_column(DateTime)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime)
    players_count: Mapped[int | None]
    game_logs_count: Mapped[int | None]
    data_through: Mapped[date | None] = mapped_column(Date)
    message: Mapped[str | None] = mapped_column(Text)


class PuntSetting(Base):
    """Which 9-cat categories are punted. One row per category that has been set."""

    __tablename__ = "punt_settings"

    category: Mapped[str] = mapped_column(String(16), primary_key=True)
    punted: Mapped[bool] = mapped_column(Boolean, default=False)
