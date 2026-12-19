"""Glue between the stored data and the pure engine functions.

Everything here is worked out from a Snapshot and cached on it, so it is computed
at most once per refresh for each (window, mode).
"""

from datetime import date, timedelta

import pandas as pd

from app.config import settings
from app.data import Snapshot
from app.engine.stats import Mode, aggregate, filter_window
from app.engine.zscores import ZScoreResult, compute_zscores, pool_min_games

WINDOW_DAYS: dict[str, int | None] = {"season": None, "30": 30, "14": 14, "7": 7}
WINDOW_LABELS = {"season": "Season", "30": "Last 30 days", "14": "Last 14 days", "7": "Last 7 days"}
ZSCORE_MODES = ("per_game", "totals")  # z-scores aren't calculated per 36 minutes


def window_bounds(snap: Snapshot, window: str) -> tuple[date | None, date | None]:
    if snap.as_of is None:
        return None, None
    days = WINDOW_DAYS[window]
    start = snap.as_of - timedelta(days=days - 1) if days else min(snap.logs["game_date"])
    return start, snap.as_of


def stat_lines(snap: Snapshot, window: str, mode: Mode) -> pd.DataFrame:
    key = ("lines", window, mode)
    if key not in snap.derived:
        if snap.has_data:
            logs = filter_window(snap.logs, snap.as_of, WINDOW_DAYS[window])
            snap.derived[key] = aggregate(logs, mode)
        else:
            snap.derived[key] = aggregate(snap.logs.iloc[0:0], mode)
    return snap.derived[key]


def zscores(snap: Snapshot, window: str, mode: Mode) -> ZScoreResult | None:
    """Z-scores for every player in the window, or None for per-36 / no data."""
    if mode not in ZSCORE_MODES:
        return None
    key = ("z", window, mode, settings.pool_size)
    if key not in snap.derived:
        lines = stat_lines(snap, window, mode)
        if lines.empty:
            snap.derived[key] = None
        else:
            snap.derived[key] = compute_zscores(
                lines, pool_size=settings.pool_size, pool_min_gp=pool_min_games(lines["gp"])
            )
    return snap.derived[key]
