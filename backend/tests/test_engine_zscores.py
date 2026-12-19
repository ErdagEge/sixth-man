"""Hand-checkable tests for app/engine/zscores.py."""

import math

import pandas as pd
import pytest

from app.engine.zscores import (
    Z_COLUMNS,
    apply_punts,
    compute_zscores,
    pool_min_games,
    validate_punts,
)


def lines(*rows: dict) -> pd.DataFrame:
    """Stat lines indexed by player id. Unspecified stats are equal for everyone
    (so their z-scores are 0) and players take no shots unless told to."""
    base = {"gp": 10, "pts": 10.0, "reb": 5.0, "ast": 3.0, "stl": 1.0, "blk": 1.0,
            "fg3m": 1.0, "tov": 2.0, "fgm": 0.0, "fga": 0.0, "ftm": 0.0, "fta": 0.0}
    return pd.DataFrame([{**base, **r} for r in rows]).set_index("id")


SQRT_1_5 = math.sqrt(1.5)  # z of 30 among 10, 20, 30: (30 - 20) / sqrt(200/3)


def test_counting_category_z_scores():
    stats = lines({"id": 1, "pts": 10}, {"id": 2, "pts": 20}, {"id": 3, "pts": 30})
    z = compute_zscores(stats, pool_size=3).z
    # mean 20, population std sqrt(((10-20)^2 + 0 + (30-20)^2) / 3) = 8.165
    assert z.loc[1, "z_pts"] == pytest.approx(-SQRT_1_5)
    assert z.loc[2, "z_pts"] == pytest.approx(0)
    assert z.loc[3, "z_pts"] == pytest.approx(SQRT_1_5)
    # Categories where everyone is equal score 0, not NaN.
    assert z.loc[3, "z_reb"] == 0


def test_turnovers_are_inverted():
    stats = lines({"id": 1, "tov": 1}, {"id": 2, "tov": 2}, {"id": 3, "tov": 3})
    z = compute_zscores(stats, pool_size=3).z
    assert z.loc[1, "z_tov"] == pytest.approx(SQRT_1_5)  # fewest turnovers = best
    assert z.loc[3, "z_tov"] == pytest.approx(-SQRT_1_5)


def test_free_throw_volume_impact():
    # A: 5/10 (.500, high volume)  B: 0.9/1 (.900, tiny volume)  C: 4/5 (.800)
    stats = lines(
        {"id": "A", "ftm": 5.0, "fta": 10.0},
        {"id": "B", "ftm": 0.9, "fta": 1.0},
        {"id": "C", "ftm": 4.0, "fta": 5.0},
    )
    result = compute_zscores(stats, pool_size=3)
    # Pool FT% = 9.9 / 16 = .61875. Impact = makes - .61875 x attempts:
    #   A = 5 - 6.1875 = -1.1875,  B = 0.9 - 0.61875 = +0.28125,  C = 4 - 3.09375 = +0.90625
    assert result.pool_ft_pct == pytest.approx(9.9 / 16)
    impacts = {"A": -1.1875, "B": 0.28125, "C": 0.90625}
    std = math.sqrt(sum(v * v for v in impacts.values()) / 3)  # their mean is exactly 0
    for pid, impact in impacts.items():
        assert result.z.loc[pid, "z_ft_pct"] == pytest.approx(impact / std)
    # The .900 shooter on 1 attempt helps LESS than the .800 shooter on 5.
    assert result.z.loc["C", "z_ft_pct"] > result.z.loc["B", "z_ft_pct"]


def test_no_attempts_means_no_percentage_impact():
    stats = lines(
        {"id": 1, "fgm": 5, "fga": 10}, {"id": 2, "fgm": 6, "fga": 10}, {"id": 3, "fgm": 0, "fga": 0}
    )
    z = compute_zscores(stats, pool_size=3).z
    assert z.loc[3, "z_fg_pct"] == pytest.approx(0)
    assert not z[Z_COLUMNS].isna().any().any()


def test_pool_is_recomputed_from_top_players():
    # Only points differ. With a pool of 2, pass 1 picks players 1 and 2, and pass 2
    # uses just them: mean 55, std 45.
    stats = lines({"id": 1, "pts": 100}, {"id": 2, "pts": 10}, {"id": 3, "pts": 0}, {"id": 4, "pts": 0})
    result = compute_zscores(stats, pool_size=2)
    assert result.pool_size == 2
    assert list(result.z["in_pool"]) == [True, True, False, False]
    assert result.z.loc[1, "z_pts"] == pytest.approx(1.0)  # (100 - 55) / 45
    assert result.z.loc[2, "z_pts"] == pytest.approx(-1.0)  # (10 - 55) / 45
    assert result.z.loc[3, "z_pts"] == pytest.approx(-55 / 45)  # outside the pool, still scored


def test_players_below_min_games_are_scored_but_not_in_pool():
    stats = lines(
        {"id": 1, "pts": 10}, {"id": 2, "pts": 20}, {"id": 3, "pts": 30},
        {"id": 4, "pts": 90, "gp": 1},  # one big game shouldn't move the averages
    )
    z = compute_zscores(stats, pool_size=10, pool_min_gp=5).z
    assert not z.loc[4, "in_pool"]
    assert z.loc[2, "z_pts"] == pytest.approx(0)  # mean still 20
    assert z.loc[4, "z_pts"] == pytest.approx(70 / math.sqrt(200 / 3))


def test_pool_min_games():
    assert pool_min_games(pd.Series([28, 10, 3])) == 7  # quarter of 28
    assert pool_min_games(pd.Series([4, 2])) == 1
    assert pool_min_games(pd.Series([2])) == 1
    assert pool_min_games(pd.Series([], dtype=int)) == 1


@pytest.fixture
def ft_punt_case():
    # X scores the most but shoots 5/12 FT. Y and Z shoot free throws well.
    return lines(
        {"id": "X", "pts": 30, "ftm": 5, "fta": 12},
        {"id": "Y", "pts": 20, "ftm": 4, "fta": 5},
        {"id": "Z", "pts": 10, "ftm": 2, "fta": 2},
    )


def test_punting_ft_moves_bad_high_volume_shooter_up(ft_punt_case):
    z = compute_zscores(ft_punt_case, pool_size=3).z
    # Unpunted: X's +1.22 points is outweighed by -1.41 free throws, so Y is #1, X #2.
    unpunted = apply_punts(z, [])
    assert unpunted.loc["Y", "rank"] == 1 and unpunted.loc["X", "rank"] == 2

    punted = apply_punts(z, ["ft_pct"])
    assert punted.loc["X", "rank"] == 1
    assert punted.loc["X", "rank_change"] == 1  # rose one place (2 -> 1)
    assert punted.loc["Y", "rank_change"] == -1  # fell one place
    assert punted.loc["X", "z_total"] == pytest.approx(z.loc["X", "z_pts"])
    assert punted.loc["X", "z_total_all"] == pytest.approx(z.loc["X", Z_COLUMNS].sum())


def test_no_punts_means_no_rank_change(ft_punt_case):
    out = apply_punts(compute_zscores(ft_punt_case, pool_size=3).z, [])
    assert (out["rank_change"] == 0).all()
    assert (out["z_total"] == out["z_total_all"]).all()


def test_tied_totals_share_a_rank():
    z = compute_zscores(lines({"id": 1}, {"id": 2}, {"id": 3, "pts": 5}), pool_size=3).z
    out = apply_punts(z, [])
    assert list(out["rank"]) == [1, 1, 3]


def test_validate_punts():
    assert validate_punts(["tov", "ft_pct"]) == ["ft_pct", "tov"]  # standard order
    with pytest.raises(ValueError, match="Unknown"):
        validate_punts(["dunks"])
    with pytest.raises(ValueError, match="At least one"):
        validate_punts(["pts", "reb", "ast", "stl", "blk", "fg3m", "fg_pct", "ft_pct", "tov"])
