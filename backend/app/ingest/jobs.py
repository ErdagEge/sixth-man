"""Refresh jobs: pull from the network, then write to the local database.

The only network calls are inside fetch_* functions in app/ingest/nba.py.
"""

import logging
import threading
from datetime import datetime, timezone

import pandas as pd
from sqlalchemy import delete, insert, select, update
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.config import settings
from app.db import SessionLocal
from app.ingest import nba
from app.models import IngestRun, Player, PlayerGameLog

log = logging.getLogger(__name__)

PLAYER_FIELDS = ["first_name", "last_name", "full_name", "team_id", "team_abbr", "position", "jersey"]
GAME_LOG_FIELDS = [c.name for c in PlayerGameLog.__table__.columns]


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _records(df: pd.DataFrame) -> list[dict]:
    """DataFrame rows as dicts, with pandas' missing values turned into None."""
    return df.astype(object).where(df.notna(), None).to_dict("records")


def _players_from_logs(logs: pd.DataFrame, known_ids: set[int]) -> pd.DataFrame:
    """Players who appear in game logs but not in the player list (rare): build a
    basic row from their most recent game so they are never silently dropped."""
    extra = logs[~logs["player_id"].isin(known_ids)]
    if extra.empty:
        return pd.DataFrame(columns=["id", *PLAYER_FIELDS])
    latest = extra.sort_values("game_date").groupby("player_id").tail(1)
    names = latest["player_name"].str.split(" ", n=1)
    log.warning("%d players found in game logs but not in the player list", len(latest))
    return pd.DataFrame(
        {
            "id": latest["player_id"].values,
            "first_name": names.str[0].values,
            "last_name": names.str[1].fillna("").values,
            "full_name": latest["player_name"].values,
            "team_id": latest["team_id"].values,
            "team_abbr": latest["team_abbr"].values,
            "position": None,
            "jersey": None,
        }
    )


def run_nba_ingest(season: str | None = None) -> IngestRun:
    """Pull the player list and all game logs for one season and store them.

    Returns the finished IngestRun (status "success" or "failed"). Never raises
    for data-source problems: the failure and its message are recorded instead.
    """
    season = season or settings.current_season
    with SessionLocal() as session:
        run = IngestRun(source="nba", season=season, status="running", started_at=_now())
        session.add(run)
        session.commit()

        try:
            index = nba.fetch_player_index(season)
            logs = nba.fetch_player_game_logs(season)

            index["full_name"] = (index["first_name"].fillna("") + " " + index["last_name"].fillna("")).str.strip()
            players = pd.concat(
                [index, _players_from_logs(logs, set(index["id"]))], ignore_index=True
            )[["id", *PLAYER_FIELDS]]
            players["updated_at"] = _now()

            # The current season's list sets each player's team and position. A past
            # season only adds players we don't know yet, so it never overwrites today's teams.
            is_current = season == settings.current_season
            for start in range(0, len(players), 500):
                stmt = sqlite_insert(Player).values(_records(players.iloc[start : start + 500]))
                if is_current:
                    stmt = stmt.on_conflict_do_update(
                        index_elements=[Player.id],
                        set_={f: stmt.excluded[f] for f in [*PLAYER_FIELDS, "updated_at"]},
                    )
                else:
                    stmt = stmt.on_conflict_do_nothing(index_elements=[Player.id])
                session.execute(stmt)

            # Replace this season's game logs in full (stats corrections included).
            session.execute(delete(PlayerGameLog).where(PlayerGameLog.season == season))
            logs["season"] = season
            if not logs.empty:
                session.execute(insert(PlayerGameLog), _records(logs[GAME_LOG_FIELDS]))

            run.status = "success"
            run.players_count = len(players)
            run.game_logs_count = len(logs)
            run.data_through = max(logs["game_date"]) if not logs.empty else None
            run.message = None if not logs.empty else f"No regular-season games found yet for {season}."
            run.finished_at = _now()
            session.commit()
            log.info("NBA refresh done: %d players, %d game logs", len(players), len(logs))
        except Exception as exc:
            session.rollback()
            if isinstance(exc, nba.NbaDataError):
                message = str(exc)
            else:
                log.exception("Unexpected error during NBA refresh")
                message = f"Unexpected error during the refresh ({type(exc).__name__}: {exc})."
            session.execute(
                update(IngestRun)
                .where(IngestRun.id == run.id)
                .values(status="failed", message=message, finished_at=_now())
            )
            session.commit()
            session.refresh(run)
        return run


# --- Running a refresh from the app's button -------------------------------------

_lock = threading.Lock()


def start_background_ingest(season: str | None = None) -> bool:
    """Start a refresh in a background thread. Returns False if one is already running."""
    if not _lock.acquire(blocking=False):
        return False

    def work() -> None:
        try:
            run_nba_ingest(season)
        finally:
            _lock.release()

    threading.Thread(target=work, name="nba-ingest", daemon=True).start()
    return True


def is_ingest_running() -> bool:
    return _lock.locked()


def mark_interrupted_runs() -> None:
    """At startup: a run still marked "running" was cut off when the app stopped."""
    with SessionLocal() as session:
        session.execute(
            update(IngestRun)
            .where(IngestRun.status == "running")
            .values(
                status="failed",
                finished_at=_now(),
                message="Interrupted: the app was stopped during this refresh. Refresh again.",
            )
        )
        session.commit()


def latest_runs() -> tuple[IngestRun | None, IngestRun | None]:
    """(most recent run, most recent successful run) for NBA data."""
    with SessionLocal() as session:
        base = select(IngestRun).where(IngestRun.source == "nba").order_by(IngestRun.id.desc()).limit(1)
        last = session.scalars(base).first()
        last_ok = session.scalars(base.where(IngestRun.status == "success")).first()
        return last, last_ok
