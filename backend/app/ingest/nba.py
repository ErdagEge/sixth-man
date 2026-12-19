"""The ONLY module that calls nba_api / stats.nba.com.

If NBA.com changes an endpoint, fixes go here. Each function returns a clean
DataFrame with our own lowercase column names, or raises NbaDataError with a
message the app can show as-is.
"""

import logging
import time
from collections.abc import Callable

import pandas as pd
from nba_api.stats.endpoints import playergamelogs, playerindex

log = logging.getLogger(__name__)

MIN_SECONDS_BETWEEN_CALLS = 1.0
RETRIES = 3
BACKOFF_SECONDS = (2, 5, 10)
TIMEOUT_SECONDS = 60

_last_call_at = 0.0


class NbaDataError(Exception):
    """stats.nba.com failed or returned something we don't recognise."""


def _call(name: str, fetch: Callable[[], pd.DataFrame]) -> pd.DataFrame:
    """Run one request politely: at most ~1 per second, with retries and backoff."""
    global _last_call_at
    last_error: Exception | None = None
    for attempt in range(RETRIES):
        wait = _last_call_at + MIN_SECONDS_BETWEEN_CALLS - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        try:
            _last_call_at = time.monotonic()
            return fetch()
        except Exception as exc:  # network errors, timeouts, bad JSON
            last_error = exc
            log.warning("%s failed (attempt %d/%d): %s", name, attempt + 1, RETRIES, exc)
            if attempt < RETRIES - 1:
                time.sleep(BACKOFF_SECONDS[attempt])
    raise NbaDataError(
        f"Couldn't get {name} from stats.nba.com after {RETRIES} tries "
        f"({type(last_error).__name__}: {last_error}). The site may be down or blocking "
        "requests; try again later."
    )


def _require_columns(df: pd.DataFrame, columns: list[str], name: str) -> None:
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise NbaDataError(
            f"stats.nba.com changed the {name} data: missing columns {', '.join(missing)}. "
            "The nba_api code in backend/app/ingest/nba.py needs updating."
        )


PLAYER_INDEX_COLUMNS = {
    "PERSON_ID": "id",
    "PLAYER_FIRST_NAME": "first_name",
    "PLAYER_LAST_NAME": "last_name",
    "TEAM_ID": "team_id",
    "TEAM_ABBREVIATION": "team_abbr",
    "POSITION": "position",
    "JERSEY_NUMBER": "jersey",
}


def fetch_player_index(season: str) -> pd.DataFrame:
    """Every player on an NBA roster this season, with team and position."""
    df = _call(
        "the player list",
        lambda: playerindex.PlayerIndex(
            season=season, league_id="00", timeout=TIMEOUT_SECONDS
        ).get_data_frames()[0],
    )
    _require_columns(df, list(PLAYER_INDEX_COLUMNS), "player list")
    if df.empty:
        raise NbaDataError(f"stats.nba.com returned an empty player list for {season}.")
    out = df[list(PLAYER_INDEX_COLUMNS)].rename(columns=PLAYER_INDEX_COLUMNS)
    out["id"] = out["id"].astype(int)
    # Players without a team (released, unsigned) come back with no team id.
    out["team_id"] = pd.to_numeric(out["team_id"], errors="coerce").astype("Int64")
    out.loc[out["team_id"] == 0, "team_id"] = pd.NA
    for col in ("first_name", "last_name", "team_abbr", "position", "jersey"):
        out[col] = out[col].astype("string").str.strip().replace("", pd.NA)
    return out


GAME_LOG_COLUMNS = {
    "PLAYER_ID": "player_id",
    "PLAYER_NAME": "player_name",
    "GAME_ID": "game_id",
    "GAME_DATE": "game_date",
    "TEAM_ID": "team_id",
    "TEAM_ABBREVIATION": "team_abbr",
    "MATCHUP": "matchup",
    "WL": "wl",
    "MIN": "min",
    "FGM": "fgm",
    "FGA": "fga",
    "FG3M": "fg3m",
    "FG3A": "fg3a",
    "FTM": "ftm",
    "FTA": "fta",
    "OREB": "oreb",
    "DREB": "dreb",
    "REB": "reb",
    "AST": "ast",
    "STL": "stl",
    "BLK": "blk",
    "TOV": "tov",
    "PF": "pf",
    "PTS": "pts",
    "PLUS_MINUS": "plus_minus",
}

COUNT_COLUMNS = [
    "fgm", "fga", "fg3m", "fg3a", "ftm", "fta", "oreb", "dreb", "reb",
    "ast", "stl", "blk", "tov", "pf", "pts", "plus_minus",
]


def fetch_player_game_logs(season: str) -> pd.DataFrame:
    """Every player's box score for every regular-season game so far, in one request."""
    df = _call(
        "the season's game logs",
        lambda: playergamelogs.PlayerGameLogs(
            season_nullable=season,
            season_type_nullable="Regular Season",
            league_id_nullable="00",
            timeout=TIMEOUT_SECONDS,
        ).get_data_frames()[0],
    )
    _require_columns(df, list(GAME_LOG_COLUMNS), "game log")
    out = df[list(GAME_LOG_COLUMNS)].rename(columns=GAME_LOG_COLUMNS)
    if out.empty:
        return out.assign(opponent_abbr=pd.Series(dtype="string"), is_home=pd.Series(dtype=bool))

    out["player_id"] = out["player_id"].astype(int)
    out["team_id"] = out["team_id"].astype(int)
    out["game_id"] = out["game_id"].astype(str)
    out["game_date"] = pd.to_datetime(out["game_date"]).dt.date
    out["min"] = pd.to_numeric(out["min"], errors="coerce").fillna(0.0)
    for col in COUNT_COLUMNS:
        out[col] = pd.to_numeric(out[col], errors="coerce").fillna(0).astype(int)

    # MATCHUP looks like "BOS vs. UTA" (home) or "LAL @ MIN" (away).
    out["is_home"] = out["matchup"].str.contains(" vs. ", regex=False)
    out["opponent_abbr"] = out["matchup"].str.split(r" vs\. | @ ", regex=True).str[-1].str.strip()
    out["wl"] = out["wl"].where(out["wl"].isin(["W", "L"]), None)

    if out.duplicated(["player_id", "game_id"]).any():
        out = out.drop_duplicates(["player_id", "game_id"], keep="last")
    return out
