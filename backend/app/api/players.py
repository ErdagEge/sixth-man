from typing import Literal

import pandas as pd
from fastapi import APIRouter, HTTPException

from app.analysis import WINDOW_DAYS, WINDOW_LABELS, stat_lines, window_bounds, zscores
from app.config import settings
from app.data import get_snapshot, to_records
from app.engine.stats import Mode
from app.engine.zscores import Z_COLUMNS, apply_punts
from app.punts import get_punted

router = APIRouter(prefix="/api")

Window = Literal["season", "30", "14", "7"]

STAT_FIELDS = ["gp", "min", "pts", "reb", "ast", "stl", "blk", "fg3m", "fgm", "fga", "fg_pct", "ftm", "fta", "ft_pct", "tov"]
RANK_FIELDS = ["z_total", "z_total_all", "rank", "rank_all", "rank_change"]


def _iso(d) -> str | None:
    return d.isoformat() if d else None


@router.get("/players")
def list_players(window: Window = "season", mode: Mode = "per_game") -> dict:
    """Every player with at least one game in the window: stat line, and (per game or
    totals) z-scores with ranks using the saved punts."""
    snap = get_snapshot()
    start, end = window_bounds(snap, window)
    punted = get_punted()
    lines = stat_lines(snap, window, mode)
    z = zscores(snap, window, mode)

    rows: list[dict] = []
    if not lines.empty:
        info = snap.players.reindex(lines.index)
        table = pd.DataFrame(
            {
                "player_id": lines.index,
                "name": info["full_name"].fillna("Unknown player").values,
                "team": info["team_abbr"].values,
                "position": info["position"].values,
            },
            index=lines.index,
        )
        table = table.join(lines[STAT_FIELDS])
        if z is not None:
            table = table.join(z.z[[*Z_COLUMNS, "in_pool"]]).join(apply_punts(z.z, punted)[RANK_FIELDS])
        rows = to_records(table)

    return {
        "season": snap.season,
        "window": window,
        "window_label": WINDOW_LABELS[window],
        "mode": mode,
        "start_date": _iso(start),
        "end_date": _iso(end),
        "zscores": None
        if z is None
        else {
            "punted": punted,
            "pool_size": z.pool_size,
            "pool_min_gp": z.pool_min_gp,
            "pool_fg_pct": round(z.pool_fg_pct, 4),
            "pool_ft_pct": round(z.pool_ft_pct, 4),
            "league_teams": settings.league_teams,
            "roster_size": settings.roster_size,
        },
        "rows": rows,
    }


@router.get("/players/{player_id}")
def player_detail(player_id: int) -> dict:
    """One player's info, per-game averages and z-scores for each window, and season game log."""
    snap = get_snapshot()
    if player_id not in snap.players.index:
        raise HTTPException(status_code=404, detail=f"No player with id {player_id} in the local data.")
    info = snap.players.loc[player_id]
    punted = get_punted()

    windows = []
    for window in WINDOW_DAYS:
        start, end = window_bounds(snap, window)
        lines = stat_lines(snap, window, "per_game")
        line = to_records(lines.loc[[player_id], STAT_FIELDS])[0] if player_id in lines.index else None
        z_line = None
        z = zscores(snap, window, "per_game")
        if z is not None and player_id in z.z.index:
            ranks = apply_punts(z.z, punted)
            row = z.z.loc[[player_id], Z_COLUMNS].join(ranks.loc[[player_id], RANK_FIELDS])
            z_line = {**to_records(row)[0], "players_ranked": len(ranks), "pool_size": z.pool_size}
        windows.append(
            {
                "window": window,
                "label": WINDOW_LABELS[window],
                "start_date": _iso(start),
                "end_date": _iso(end),
                "stats": line,
                "z": z_line,
            }
        )

    games = snap.logs[snap.logs["player_id"] == player_id].sort_values("game_date", ascending=False)
    game_log = games[
        ["game_id", "game_date", "team_abbr", "opponent_abbr", "is_home", "wl", "min",
         "pts", "reb", "ast", "stl", "blk", "fg3m", "fgm", "fga", "ftm", "fta", "tov", "plus_minus"]
    ].copy()
    game_log["game_date"] = game_log["game_date"].map(lambda d: d.isoformat())

    return {
        "season": snap.season,
        "as_of": _iso(snap.as_of),
        "punted": punted,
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
