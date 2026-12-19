"""The refresh job, with stats.nba.com replaced by fake data (no network)."""

import pandas as pd
import pytest
from sqlalchemy import func, select

from app.db import SessionLocal
from app.ingest import jobs, nba
from app.models import IngestRun, Player, PlayerGameLog
from tests.conftest import fake_index, fake_logs


@pytest.fixture
def fake_nba(monkeypatch):
    state = {
        "index": fake_index([(1, "Ann", "Ace", 10, "AAA", "G"), (2, "Bo", "Big", 20, "BBB", "C")]),
        "logs": fake_logs([
            {"player_id": 1, "game_id": "g1", "day": 10, "pts": 20},
            {"player_id": 1, "game_id": "g2", "day": 12, "pts": 30},
            {"player_id": 2, "game_id": "g1", "day": 10, "pts": 8, "team": "BBB", "opp": "AAA", "home": False},
        ]),
    }
    monkeypatch.setattr(nba, "fetch_player_index", lambda season: state["index"].copy())
    monkeypatch.setattr(nba, "fetch_player_game_logs", lambda season: state["logs"].copy())
    return state


def count(model):
    with SessionLocal() as s:
        return s.scalar(select(func.count()).select_from(model))


def test_successful_refresh_stores_players_and_logs(fake_nba):
    run = jobs.run_nba_ingest("2026-27")
    assert run.status == "success"
    assert (run.players_count, run.game_logs_count) == (2, 3)
    assert run.data_through.isoformat() == "2026-12-12"
    assert count(Player) == 2 and count(PlayerGameLog) == 3


def test_refreshing_twice_replaces_instead_of_duplicating(fake_nba):
    jobs.run_nba_ingest("2026-27")
    fake_nba["index"].loc[0, "team_abbr"] = "CCC"  # player 1 was traded
    jobs.run_nba_ingest("2026-27")
    assert count(PlayerGameLog) == 3
    with SessionLocal() as s:
        assert s.get(Player, 1).team_abbr == "CCC"


def test_failure_is_recorded_and_old_data_is_kept(fake_nba, monkeypatch):
    jobs.run_nba_ingest("2026-27")

    def broken(season):
        raise nba.NbaDataError("stats.nba.com changed the game log data: missing columns PTS.")

    monkeypatch.setattr(nba, "fetch_player_game_logs", broken)
    run = jobs.run_nba_ingest("2026-27")
    assert run.status == "failed"
    assert "missing columns PTS" in run.message
    assert count(PlayerGameLog) == 3  # the earlier good data is untouched


def test_player_only_in_game_logs_is_not_dropped(fake_nba):
    extra = fake_logs([{"player_id": 99, "game_id": "g3", "day": 11, "name": "New Guy Jr.", "team": "AAA"}])
    fake_nba["logs"] = pd.concat([fake_nba["logs"], extra], ignore_index=True)
    jobs.run_nba_ingest("2026-27")
    with SessionLocal() as s:
        p = s.get(Player, 99)
        assert p.full_name == "New Guy Jr." and p.team_abbr == "AAA"


def test_past_season_does_not_overwrite_current_teams(fake_nba):
    jobs.run_nba_ingest("2026-27")
    fake_nba["index"].loc[0, "team_abbr"] = "OLD"
    jobs.run_nba_ingest("2025-26")
    with SessionLocal() as s:
        assert s.get(Player, 1).team_abbr == "AAA"


def test_interrupted_runs_are_marked_failed():
    with SessionLocal() as s:
        s.add(IngestRun(source="nba", season="2026-27", status="running", started_at=jobs._now()))
        s.commit()
    jobs.mark_interrupted_runs()
    run, _ = jobs.latest_runs()
    assert run.status == "failed" and "Interrupted" in run.message


# --- Parsing of the raw stats.nba.com response -----------------------------------

def raw_game_logs(**overrides):
    row = {c: 1 for c in nba.GAME_LOG_COLUMNS}
    row.update(PLAYER_ID=5, PLAYER_NAME="X", GAME_ID="0022600001", GAME_DATE="2026-12-18T00:00:00",
               TEAM_ID=7, TEAM_ABBREVIATION="LAL", MATCHUP="LAL @ MIN", WL="L", MIN=36.58)
    row.update(overrides)
    return pd.DataFrame([row])


def test_game_log_parsing_reads_home_away_and_opponent(monkeypatch):
    raw = pd.concat([raw_game_logs(), raw_game_logs(PLAYER_ID=6, MATCHUP="BOS vs. UTA")], ignore_index=True)
    monkeypatch.setattr(nba, "_call", lambda name, fetch: raw)
    out = nba.fetch_player_game_logs("2026-27")
    assert list(out["is_home"]) == [False, True]
    assert list(out["opponent_abbr"]) == ["MIN", "UTA"]
    assert out["min"].iloc[0] == pytest.approx(36.58)


def test_changed_endpoint_gives_clear_error(monkeypatch):
    monkeypatch.setattr(nba, "_call", lambda name, fetch: raw_game_logs().drop(columns=["PTS"]))
    with pytest.raises(nba.NbaDataError, match="missing columns PTS"):
        nba.fetch_player_game_logs("2026-27")


def test_network_failure_retries_then_gives_clear_error(monkeypatch):
    monkeypatch.setattr(nba, "BACKOFF_SECONDS", (0, 0, 0))
    monkeypatch.setattr(nba, "MIN_SECONDS_BETWEEN_CALLS", 0)
    calls = []

    def fetch():
        calls.append(1)
        raise TimeoutError("read timed out")

    with pytest.raises(nba.NbaDataError, match="after 3 tries"):
        nba._call("the player list", fetch)
    assert len(calls) == 3
