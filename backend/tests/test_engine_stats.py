"""Hand-checkable tests for app/engine/stats.py."""

from datetime import date

import pandas as pd
import pytest

from app.engine.stats import aggregate, filter_window


def game(player_id, day, **stats):
    row = {c: 0 for c in ["min", "pts", "reb", "ast", "stl", "blk", "fg3m", "fgm", "fga", "ftm", "fta", "tov"]}
    row.update(stats)
    return {"player_id": player_id, "game_date": date(2026, 12, day), **row}


@pytest.fixture
def logs():
    # Player 1: two games. Player 2: one game with no free throws.
    return pd.DataFrame(
        [
            game(1, 10, min=30, pts=20, reb=4, fgm=8, fga=16, ftm=4, fta=5, tov=2),
            game(1, 18, min=40, pts=30, reb=6, fgm=10, fga=20, ftm=9, fta=10, tov=4),
            game(2, 15, min=18, pts=9, reb=10, fgm=4, fga=5, ftm=0, fta=0, tov=1),
        ]
    )


def test_totals_are_plain_sums(logs):
    out = aggregate(logs, "totals")
    p1 = out.loc[1]
    assert p1["gp"] == 2
    assert p1["min"] == 70
    assert p1["pts"] == 50
    assert p1["fgm"] == 18 and p1["fga"] == 36


def test_per_game_divides_by_games_played(logs):
    p1 = aggregate(logs, "per_game").loc[1]
    assert p1["pts"] == 25  # (20 + 30) / 2
    assert p1["reb"] == 5
    assert p1["min"] == 35
    assert p1["tov"] == 3


def test_per_36_scales_by_total_minutes(logs):
    out = aggregate(logs, "per_36")
    # Player 1: 50 points in 70 minutes -> 50 * 36 / 70 = 25.714...
    assert out.loc[1, "pts"] == pytest.approx(50 * 36 / 70)
    # Player 2: 10 rebounds in 18 minutes -> 20 per 36
    assert out.loc[2, "reb"] == pytest.approx(20)
    # Minutes column still shows minutes per game, not "36".
    assert out.loc[1, "min"] == 35


def test_percentages_come_from_summed_makes_and_attempts(logs):
    p1 = aggregate(logs, "per_game").loc[1]
    # FG: 18 / 36 = .500 (averaging the games' .500 and .500 would agree here) ...
    assert p1["fg_pct"] == pytest.approx(0.5)
    # ... but FT: 13 / 15 = .867, NOT the average of .800 and .900 (.850).
    assert p1["ft_pct"] == pytest.approx(13 / 15)


def test_percentages_are_same_in_every_mode(logs):
    pcts = [aggregate(logs, m).loc[1, "ft_pct"] for m in ("per_game", "per_36", "totals")]
    assert pcts[0] == pytest.approx(pcts[1]) == pytest.approx(pcts[2])


def test_no_attempts_gives_missing_percentage(logs):
    assert pd.isna(aggregate(logs, "per_game").loc[2, "ft_pct"])


def test_zero_minutes_gives_missing_per_36():
    one = pd.DataFrame([game(3, 10, min=0, pts=0)])
    assert pd.isna(aggregate(one, "per_36").loc[3, "pts"])


def test_unknown_mode_is_rejected(logs):
    with pytest.raises(ValueError):
        aggregate(logs, "per_48")


def test_window_counts_calendar_days_including_as_of(logs):
    as_of = date(2026, 12, 18)
    # Last 7 days ending Dec 18 = Dec 12..18: keeps the Dec 18 and Dec 15 games, not Dec 10.
    last7 = filter_window(logs, as_of, 7)
    assert sorted(last7["game_date"]) == [date(2026, 12, 15), date(2026, 12, 18)]
    # Last 9 days = Dec 10..18: includes Dec 10.
    assert len(filter_window(logs, as_of, 9)) == 3


def test_season_window_keeps_everything_up_to_as_of(logs):
    assert len(filter_window(logs, date(2026, 12, 18), None)) == 3
    assert len(filter_window(logs, date(2026, 12, 15), None)) == 2


def test_window_then_aggregate(logs):
    last7 = aggregate(filter_window(logs, date(2026, 12, 18), 7), "per_game")
    assert last7.loc[1, "gp"] == 1
    assert last7.loc[1, "pts"] == 30
