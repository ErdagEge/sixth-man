"""Reads the local database into DataFrames for the engine. No network calls.

Results are kept in memory until the next successful refresh (from the app's
button or the `ingest` command), so pages stay fast.
"""

import threading
from dataclasses import dataclass, field
from datetime import date

import pandas as pd
from sqlalchemy import func, select

from app.config import settings
from app.db import SessionLocal
from app.models import IngestRun, Player, PlayerGameLog


@dataclass(frozen=True)
class Snapshot:
    season: str
    version: int  # id of the latest successful refresh (0 = never refreshed)
    players: pd.DataFrame  # indexed by player id
    logs: pd.DataFrame  # this season's game logs
    as_of: date | None  # latest game date in the data
    # Results worked out from this data (stat lines, z-scores), kept until the next refresh.
    derived: dict = field(default_factory=dict, compare=False, repr=False)

    @property
    def has_data(self) -> bool:
        return not self.logs.empty


_cache: Snapshot | None = None
_cache_lock = threading.Lock()


def _current_version(session) -> int:
    return session.scalar(
        select(func.max(IngestRun.id)).where(IngestRun.source == "nba", IngestRun.status == "success")
    ) or 0


def get_snapshot() -> Snapshot:
    global _cache
    season = settings.current_season
    with SessionLocal() as session:
        version = _current_version(session)
        with _cache_lock:
            if _cache is not None and _cache.version == version and _cache.season == season:
                return _cache
            conn = session.connection()
            players = pd.read_sql(select(Player), conn).set_index("id")
            logs = pd.read_sql(select(PlayerGameLog).where(PlayerGameLog.season == season), conn)
            logs["game_date"] = pd.to_datetime(logs["game_date"]).dt.date
            as_of = max(logs["game_date"]) if not logs.empty else None
            _cache = Snapshot(season, version, players, logs, as_of)
            return _cache


def to_records(df: pd.DataFrame, decimals: int = 4) -> list[dict]:
    """DataFrame rows as JSON-safe dicts (missing values become null)."""
    df = df.round(decimals)
    return df.astype(object).where(df.notna(), None).to_dict("records")
