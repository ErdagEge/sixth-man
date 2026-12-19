"""Z-scores and punts through the API, with fake NBA data stored by the real refresh job."""

import pytest
from fastapi.testclient import TestClient

from app.ingest import jobs, nba
from app.main import app
from tests.conftest import fake_index, fake_logs

client = TestClient(app)


@pytest.fixture
def league(monkeypatch):
    # X scores most but shoots 5/12 FT; Y and Z shoot free throws well. One game each.
    index = fake_index([(1, "Xavier", "X", 10, "AAA", "F"), (2, "Yan", "Y", 10, "AAA", "G"), (3, "Zed", "Z", 20, "BBB", "C")])
    logs = fake_logs([
        {"player_id": 1, "game_id": "g1", "day": 18, "pts": 30, "ftm": 5, "fta": 12},
        {"player_id": 2, "game_id": "g1", "day": 18, "pts": 20, "ftm": 4, "fta": 5},
        {"player_id": 3, "game_id": "g2", "day": 18, "pts": 10, "ftm": 2, "fta": 2},
    ])
    monkeypatch.setattr(nba, "fetch_player_index", lambda season: index)
    monkeypatch.setattr(nba, "fetch_player_game_logs", lambda season: logs)
    assert jobs.run_nba_ingest("2026-27").status == "success"


def by_id(body):
    return {r["player_id"]: r for r in body["rows"]}


def test_punts_default_to_none_and_are_saved():
    body = client.get("/api/punts").json()
    assert body["punted"] == []
    assert [c["label"] for c in body["categories"]] == ["PTS", "REB", "AST", "STL", "BLK", "3PM", "FG%", "FT%", "TO"]

    saved = client.put("/api/punts", json={"punted": ["tov", "ft_pct"]}).json()
    assert saved["punted"] == ["ft_pct", "tov"]
    assert client.get("/api/punts").json()["punted"] == ["ft_pct", "tov"]

    assert client.put("/api/punts", json={"punted": []}).json()["punted"] == []


def test_bad_punts_are_rejected():
    assert client.put("/api/punts", json={"punted": ["dunks"]}).status_code == 422
    everything = [c["key"] for c in client.get("/api/punts").json()["categories"]]
    response = client.put("/api/punts", json={"punted": everything})
    assert response.status_code == 422
    assert "At least one" in response.json()["detail"]


def test_players_include_zscores_and_ranks(league):
    body = client.get("/api/players?mode=per_game").json()
    assert body["zscores"]["punted"] == []
    assert body["zscores"]["pool_size"] == 3  # fewer players than 14 x 13
    rows = by_id(body)
    assert rows[2]["rank"] == 1 and rows[1]["rank"] == 2  # Y ahead of X before punting
    assert all(r["rank_change"] == 0 for r in rows.values())
    assert rows[1]["z_pts"] > 0 and rows[1]["z_ft_pct"] < 0


def test_punting_ft_moves_x_up(league):
    client.put("/api/punts", json={"punted": ["ft_pct"]})
    body = client.get("/api/players?mode=per_game").json()
    assert body["zscores"]["punted"] == ["ft_pct"]
    rows = by_id(body)
    assert rows[1]["rank"] == 1 and rows[1]["rank_all"] == 2 and rows[1]["rank_change"] == 1
    assert rows[1]["z_total"] == pytest.approx(rows[1]["z_pts"], abs=1e-3)


def test_totals_mode_has_zscores_but_per_36_does_not(league):
    assert client.get("/api/players?mode=totals").json()["zscores"] is not None
    body = client.get("/api/players?mode=per_36").json()
    assert body["zscores"] is None
    assert "z_pts" not in body["rows"][0]


def test_player_detail_includes_zscore_breakdown(league):
    client.put("/api/punts", json={"punted": ["ft_pct"]})
    body = client.get("/api/players/1").json()
    assert body["punted"] == ["ft_pct"]
    season = next(w for w in body["windows"] if w["window"] == "season")
    assert season["z"]["rank"] == 1 and season["z"]["rank_all"] == 2
    assert season["z"]["players_ranked"] == 3
    assert season["z"]["z_ft_pct"] < 0
