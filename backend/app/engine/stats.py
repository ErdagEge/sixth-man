"""Turn game logs into per-player stat lines. Pure functions: no I/O.

Input `logs` is a DataFrame with one row per player per game and at least the
columns player_id, game_date and the COUNTING columns below.
"""

from datetime import date, timedelta
from typing import Literal

import numpy as np
import pandas as pd

Mode = Literal["per_game", "per_36", "totals"]

# Summed, then divided per game or per minute. FG% and FT% are computed from the
# summed makes and attempts, never by averaging each game's percentage.
COUNTING = ["min", "pts", "reb", "ast", "stl", "blk", "fg3m", "fgm", "fga", "ftm", "fta", "tov"]


def filter_window(logs: pd.DataFrame, as_of: date, days: int | None) -> pd.DataFrame:
    """Games in the `days` calendar days ending on `as_of` (inclusive), or every game
    up to `as_of` when days is None. Last 7 days with as_of = Dec 18 is Dec 12-18."""
    game_dates = pd.to_datetime(logs["game_date"])
    keep = game_dates <= pd.Timestamp(as_of)
    if days is not None:
        keep &= game_dates >= pd.Timestamp(as_of - timedelta(days=days - 1))
    return logs[keep]


def aggregate(logs: pd.DataFrame, mode: Mode = "per_game") -> pd.DataFrame:
    """One row per player (indexed by player_id) with gp, the COUNTING columns, fg_pct
    and ft_pct.

    - per_game: totals / games played; `min` is minutes per game.
    - per_36:   totals * 36 / total minutes; `min` stays minutes per game.
    - totals:   plain sums; `min` is total minutes.
    Percentages are NaN when the player has no attempts.
    """
    if mode not in ("per_game", "per_36", "totals"):
        raise ValueError(f"unknown mode {mode!r}")

    grouped = logs.groupby("player_id")
    totals = grouped[COUNTING].sum().astype(float)
    gp = grouped.size().rename("gp")

    if mode == "totals":
        out = totals.copy()
    elif mode == "per_game":
        out = totals.div(gp, axis=0)
    else:
        minutes = totals["min"].replace(0, np.nan)
        out = totals.mul(36).div(minutes, axis=0)
        out["min"] = totals["min"] / gp

    out.insert(0, "gp", gp)
    out["fg_pct"] = totals["fgm"] / totals["fga"].replace(0, np.nan)
    out["ft_pct"] = totals["ftm"] / totals["fta"].replace(0, np.nan)
    return out
