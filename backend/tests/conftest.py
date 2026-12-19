"""Test setup: every test run uses its own throwaway database, never data/."""

import os
import tempfile
from datetime import date
from pathlib import Path

# Must happen before anything imports app.config.
_tmp = Path(tempfile.mkdtemp(prefix="sixth-man-tests-"))
os.environ["DATABASE_PATH"] = str(_tmp / "test.db")
os.environ["NBA_SEASON"] = "2026-27"

import pandas as pd  # noqa: E402
import pytest  # noqa: E402

from app import data  # noqa: E402
from app.db import Base, engine, init_db  # noqa: E402


@pytest.fixture(autouse=True)
def clean_db():
    init_db()
    yield
    Base.metadata.drop_all(engine)
    data._cache = None


def fake_index(rows: list[tuple]) -> pd.DataFrame:
    """rows: (id, first, last, team_id, team_abbr, position)"""
    return pd.DataFrame(
        [
            {"id": r[0], "first_name": r[1], "last_name": r[2], "team_id": r[3],
             "team_abbr": r[4], "position": r[5], "jersey": "1"}
            for r in rows
        ]
    )


def fake_logs(rows: list[dict]) -> pd.DataFrame:
    """rows: dicts with player_id, game_id, day (December 2026), team, opp, home, and stats."""
    out = []
    for r in rows:
        stats = {c: r.get(c, 0) for c in [
            "fgm", "fga", "fg3m", "fg3a", "ftm", "fta", "oreb", "dreb", "reb",
            "ast", "stl", "blk", "tov", "pf", "pts", "plus_minus"]}
        out.append({
            "player_id": r["player_id"], "player_name": r.get("name", "Some Player"),
            "game_id": r["game_id"], "game_date": date(2026, 12, r["day"]),
            "team_id": r.get("team_id", 1), "team_abbr": r.get("team", "AAA"),
            "matchup": f"{r.get('team', 'AAA')} {'vs.' if r.get('home', True) else '@'} {r.get('opp', 'BBB')}",
            "wl": "W", "min": r.get("min", 30.0), **stats,
            "is_home": r.get("home", True), "opponent_abbr": r.get("opp", "BBB"),
        })
    return pd.DataFrame(out)
