import pytest
from fastapi.testclient import TestClient

from app.ingest import jobs, nba
from app.main import app
from tests.conftest import fake_index, fake_logs

client = TestClient(app)


@pytest.fixture
def loaded(monkeypatch):
    """Two players' games stored through the real refresh job (with fake NBA data)."""
    index = fake_index([(1, "Ann", "Ace", 10, "AAA", "G"), (2, "Bo", "Big", None, None, "C")])
    logs = fake_logs([
        # Player 1: 20 pts on Dec 1, 30 pts on Dec 18.
        {"player_id": 1, "game_id": "g1", "day": 1, "min": 30, "pts": 20, "ftm": 4, "fta": 5},
        {"player_id": 1, "game_id": "g2", "day": 18, "min": 40, "pts": 30, "ftm": 9, "fta": 10},
        # Player 2: one game on Dec 2, so not in the last 7 days.
        {"player_id": 2, "game_id": "g3", "day": 2, "min": 18, "reb": 10},
    ])
    monkeypatch.setattr(nba, "fetch_player_index", lambda season: index)
    monkeypatch.setattr(nba, "fetch_player_game_logs", lambda season: logs)
    assert jobs.run_nba_ingest("2026-27").status == "success"


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


def test_status_before_any_data():
    body = client.get("/api/status").json()
    assert body["has_data"] is False
    assert body["last_run"] is None
    assert client.get("/api/players").json()["rows"] == []


def test_status_with_data(loaded):
    body = client.get("/api/status").json()
    assert body["has_data"] is True
    assert body["data_through"] == "2026-12-18"
    assert body["last_success"]["game_logs_count"] == 3


def test_players_season_per_game(loaded):
    body = client.get("/api/players?window=season&mode=per_game").json()
    rows = {r["player_id"]: r for r in body["rows"]}
    assert rows[1]["name"] == "Ann Ace" and rows[1]["team"] == "AAA"
    assert rows[1]["gp"] == 2 and rows[1]["pts"] == 25
    assert rows[1]["ft_pct"] == pytest.approx(13 / 15, abs=1e-4)
    assert rows[2]["team"] is None  # no current team: shown as FA
    assert rows[2]["ft_pct"] is None  # no attempts
    assert (body["start_date"], body["end_date"]) == ("2026-12-01", "2026-12-18")


def test_players_last_7_days(loaded):
    body = client.get("/api/players?window=7").json()
    assert [r["player_id"] for r in body["rows"]] == [1]
    assert body["rows"][0]["pts"] == 30
    assert body["start_date"] == "2026-12-12"


def test_players_totals_and_per_36(loaded):
    totals = client.get("/api/players?mode=totals").json()["rows"]
    assert next(r for r in totals if r["player_id"] == 1)["pts"] == 50
    per36 = client.get("/api/players?mode=per_36").json()["rows"]
    assert next(r for r in per36 if r["player_id"] == 2)["reb"] == 20


def test_bad_window_is_rejected():
    assert client.get("/api/players?window=3").status_code == 422


def test_player_detail(loaded):
    body = client.get("/api/players/1").json()
    assert body["player"]["name"] == "Ann Ace"
    assert [g["game_date"] for g in body["game_log"]] == ["2026-12-18", "2026-12-01"]
    by_window = {w["window"]: w for w in body["windows"]}
    assert by_window["season"]["stats"]["pts"] == 25
    assert by_window["7"]["stats"]["pts"] == 30


def test_player_detail_no_games_in_window(loaded):
    by_window = {w["window"]: w for w in client.get("/api/players/2").json()["windows"]}
    assert by_window["7"]["stats"] is None


def test_unknown_player_is_404(loaded):
    assert client.get("/api/players/12345").status_code == 404
