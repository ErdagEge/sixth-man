from datetime import timedelta
from typing import Literal

import pandas as pd
from fastapi import APIRouter, HTTPException

from app.data import Snapshot, get_snapshot, to_records
from app.engine.stats import Mode, aggregate, filter_window

router = APIRouter(prefix="/api")

Window = Literal["season", "30", "14", "7"]
WINDOW_DAYS: dict[str, int | None] = {"season": None, "30": 30, "14": 14, "7": 7}
WINDOW_LABELS = {"season": "Season", "30": "Last 30 days", "14": "Last 14 days", "7": "Last 7 days"}

STAT_FIELDS = ["gp", "min", "pts", "reb", "ast", "stl", "blk", "fg3m", "fgm", "fga", "fg_pct", "ftm", "fta", "ft_pct", "tov"]


def _window_bounds(snap: Snapshot, window: str) -> tuple[str | None, str | None]:
    if snap.as_of is None:
        return None, None
    days = WINDOW_DAYS[window]
    start = snap.as_of - timedelta(days=days - 1) if days else min(snap.logs["game_date"])
    return start.isoformat(), snap.as_of.isoformat()


def _stat_lines(snap: Snapshot, window: str, mode: Mode) -> pd.DataFrame:
    logs = filter_window(snap.logs, snap.as_of, WINDOW_DAYS[window])
    return aggregate(logs, mode)


@router.get("/players")
def list_players(window: Window = "season", mode: Mode = "per_game") -> dict:
    """Every player with at least one game in the window, with their stat line."""
    snap = get_snapshot()
    start, end = _window_bounds(snap, window)
    rows: list[dict] = []
    if snap.has_data:
        lines = _stat_lines(snap, window, mode)
        info = snap.players.reindex(lines.index)
        table = pd.DataFrame(
            {
                "player_id": lines.index,
                "name": info["full_name"].fillna("Unknown player").values,
                "team": info["team_abbr"].values,
                "position": info["position"].values,
            }
        )
        table[STAT_FIELDS] = lines[STAT_FIELDS].values
        rows = to_records(table)
    return {
        "season": snap.season,
        "window": window,
        "window_label": WINDOW_LABELS[window],
        "mode": mode,
        "start_date": start,
        "end_date": end,
        "rows": rows,
    }


@router.get("/players/{player_id}")
def player_detail(player_id: int) -> dict:
    """One player's info, per-game averages for each window, and season game log."""
    snap = get_snapshot()
    if player_id not in snap.players.index:
        raise HTTPException(status_code=404, detail=f"No player with id {player_id} in the local data.")
    info = snap.players.loc[player_id]

    windows = []
    for window in WINDOW_DAYS:
        start, end = _window_bounds(snap, window)
        lines = _stat_lines(snap, window, "per_game") if snap.has_data else pd.DataFrame()
        line = to_records(lines.loc[[player_id], STAT_FIELDS])[0] if player_id in lines.index else None
        windows.append({"window": window, "label": WINDOW_LABELS[window], "start_date": start, "end_date": end, "stats": line})

    games = snap.logs[snap.logs["player_id"] == player_id].sort_values("game_date", ascending=False)
    game_log = games[
        ["game_id", "game_date", "team_abbr", "opponent_abbr", "is_home", "wl", "min",
         "pts", "reb", "ast", "stl", "blk", "fg3m", "fgm", "fga", "ftm", "fta", "tov", "plus_minus"]
    ].copy()
    game_log["game_date"] = game_log["game_date"].map(lambda d: d.isoformat())

    return {
        "season": snap.season,
        "as_of": snap.as_of.isoformat() if snap.as_of else None,
        "player": {
            "player_id": player_id,
            "name": info["full_name"],
            "team": info["team_abbr"] if pd.notna(info["team_abbr"]) else None,
            "position": info["position"] if pd.notna(info["position"]) else None,
            "jersey": info["jersey"] if pd.notna(info["jersey"]) else None,
        },
        "windows": windows,
        "game_log": to_records(game_log, decimals=2),
    }
