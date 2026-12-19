"""9-cat z-scores and punt rankings. Pure functions: no I/O.

Input `stats` is the output of engine.stats.aggregate() in "per_game" or "totals"
mode: one row per player (indexed by player_id) with gp, the counting stats and
fgm/fga/ftm/fta.
"""

from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np
import pandas as pd

CATEGORIES = ("pts", "reb", "ast", "stl", "blk", "fg3m", "fg_pct", "ft_pct", "tov")
CATEGORY_LABELS = {
    "pts": "PTS", "reb": "REB", "ast": "AST", "stl": "STL", "blk": "BLK",
    "fg3m": "3PM", "fg_pct": "FG%", "ft_pct": "FT%", "tov": "TO",
}
COUNTING = ("pts", "reb", "ast", "stl", "blk", "fg3m", "tov")
INVERTED = {"tov"}  # fewer is better
PERCENTAGES = {"fg_pct": ("fgm", "fga"), "ft_pct": ("ftm", "fta")}
Z_COLUMNS = [f"z_{c}" for c in CATEGORIES]


@dataclass(frozen=True)
class ZScoreResult:
    z: pd.DataFrame  # z_<category> columns, z_total_all, in_pool; indexed by player_id
    pool_size: int  # players actually in the pool
    pool_min_gp: int  # games needed to be considered for the pool
    pool_fg_pct: float  # the pool's FG% (total makes / total attempts)
    pool_ft_pct: float


def pool_min_games(gp: pd.Series, share: float = 0.25) -> int:
    """Games a player needs to be considered for the pool: a quarter of the most
    games anyone has played in the window (at least 1). Keeps tiny samples from
    setting the averages; those players still get z-scores."""
    if gp.empty:
        return 1
    return max(1, int(round(gp.max() * share)))


def _zscore(values: pd.Series, pool: pd.Index) -> pd.Series:
    sample = values.loc[pool]
    std = sample.std(ddof=0)
    if not np.isfinite(std) or std == 0:
        return pd.Series(0.0, index=values.index)
    return (values - sample.mean()) / std


def _z_against_pool(stats: pd.DataFrame, pool: pd.Index) -> tuple[pd.DataFrame, dict[str, float]]:
    out = pd.DataFrame(index=stats.index)
    pool_pcts: dict[str, float] = {}
    for cat in CATEGORIES:
        if cat in PERCENTAGES:
            makes, attempts = PERCENTAGES[cat]
            pool_attempts = stats.loc[pool, attempts].sum()
            avg = stats.loc[pool, makes].sum() / pool_attempts if pool_attempts > 0 else 0.0
            pool_pcts[cat] = avg
            # Volume impact: makes above what a pool-average shooter would make on the
            # same attempts. Equals (player% - pool%) x attempts, and is 0 with no attempts.
            values = stats[makes] - avg * stats[attempts]
        else:
            values = stats[cat]
        z = _zscore(values.astype(float).fillna(0.0), pool)
        out[f"z_{cat}"] = -z if cat in INVERTED else z
    return out, pool_pcts


def compute_zscores(stats: pd.DataFrame, pool_size: int, pool_min_gp: int = 1) -> ZScoreResult:
    """Z-score every player against the top `pool_size` players.

    Pass 1 measures everyone against all pool candidates (gp >= pool_min_gp) and
    picks the top `pool_size` candidates by total. Pass 2 recomputes the averages
    and spreads from that pool alone, and z-scores everyone against it.
    """
    candidates = stats.index[stats["gp"] >= pool_min_gp]
    if candidates.empty:
        candidates = stats.index

    first, _ = _z_against_pool(stats, candidates)
    first_total = first.sum(axis=1)
    pool = first_total.loc[candidates].nlargest(min(pool_size, len(candidates))).index

    z, pool_pcts = _z_against_pool(stats, pool)
    z["z_total_all"] = z[Z_COLUMNS].sum(axis=1)
    z["in_pool"] = z.index.isin(pool)
    return ZScoreResult(
        z=z,
        pool_size=len(pool),
        pool_min_gp=pool_min_gp,
        pool_fg_pct=pool_pcts["fg_pct"],
        pool_ft_pct=pool_pcts["ft_pct"],
    )


def validate_punts(punted: Iterable[str]) -> list[str]:
    """Clean list of punted categories, in standard order. At least one category
    must stay unpunted."""
    chosen = set(punted)
    unknown = chosen - set(CATEGORIES)
    if unknown:
        raise ValueError(f"Unknown categories: {', '.join(sorted(unknown))}")
    if len(chosen) == len(CATEGORIES):
        raise ValueError("At least one category must stay unpunted.")
    return [c for c in CATEGORIES if c in chosen]


def apply_punts(z: pd.DataFrame, punted: Iterable[str]) -> pd.DataFrame:
    """Totals and ranks with and without punts.

    Returns, per player: z_total (sum over categories that aren't punted),
    z_total_all (all 9), rank and rank_all (1 = best), and rank_change
    = rank_all - rank, so a positive number means the player rises when punting.
    """
    kept = [f"z_{c}" for c in CATEGORIES if c not in set(validate_punts(punted))]
    out = pd.DataFrame(index=z.index)
    out["z_total"] = z[kept].sum(axis=1)
    out["z_total_all"] = z[Z_COLUMNS].sum(axis=1)
    out["rank"] = out["z_total"].rank(ascending=False, method="min").astype(int)
    out["rank_all"] = out["z_total_all"].rank(ascending=False, method="min").astype(int)
    out["rank_change"] = out["rank_all"] - out["rank"]
    return out
