import pytest

from app.db.models import Club
from tests.conftest import pick_lineup


@pytest.fixture
def live_match(client, manager_with_club):
    client.post("/seasons", headers=manager_with_club)
    club_id = client.get("/me/club", headers=manager_with_club).json()["id"]
    fixtures = client.post("/seasons/current/rounds/play", headers=manager_with_club).json()
    mine = next(f for f in fixtures if club_id in (f["home_club"]["id"], f["away_club"]["id"]))
    side = "home" if mine["home_club"]["id"] == club_id else "away"
    return mine, side, fixtures


def goals_of(detail):
    goals = [e for e in detail["events"] if e["type"] == "attack" and e["outcome"] == "goal"]
    return tuple(sum(e["side"] == side for e in goals) for side in ("home", "away"))


def test_mentality_is_saved_with_lineup(client, manager_with_club):
    assert client.get("/me/lineup", headers=manager_with_club).json()["mentality"] == "control"
    players = client.get("/me/club", headers=manager_with_club).json()["players"]
    body = {
        "formation": "2-1-1",
        "players": pick_lineup(players, {"GK": 1, "DF": 2, "MF": 1, "FW": 1}),
        "mentality": "attack",
    }
    response = client.put("/me/lineup", json=body, headers=manager_with_club)
    assert response.status_code == 200
    assert response.json()["mentality"] == "attack"

    del body["mentality"]
    assert client.put("/me/lineup", json=body, headers=manager_with_club).json()["mentality"] == "attack"
    body["mentality"] = "park the bus"
    assert client.put("/me/lineup", json=body, headers=manager_with_club).status_code == 422


def test_saved_mentality_is_used_in_match(client, manager_with_club):
    players = client.get("/me/club", headers=manager_with_club).json()["players"]
    body = {
        "formation": "2-1-1",
        "players": pick_lineup(players, {"GK": 1, "DF": 2, "MF": 1, "FW": 1}),
        "mentality": "defense",
    }
    client.put("/me/lineup", json=body, headers=manager_with_club)
    client.post("/seasons", headers=manager_with_club)
    fixtures = client.post("/seasons/current/rounds/play", headers=manager_with_club).json()
    mine = next(f for f in fixtures if f["live"])
    detail = client.get(f"/fixtures/{mine['id']}").json()
    club_id = client.get("/me/club", headers=manager_with_club).json()["id"]
    side = "home" if mine["home_club"]["id"] == club_id else "away"
    assert detail[f"{side}_mentality"] == "defense"


def test_own_match_is_live_until_finished(client, manager_with_club, live_match):
    mine, _, fixtures = live_match
    assert mine["live"] is True and mine["played"] is False and mine["home_goals"] is None
    assert all(f["played"] and not f["live"] for f in fixtures if f["id"] != mine["id"])
    assert sum(row["played"] for row in client.get("/seasons/current/standings").json()) == 2

    finished = client.post(f"/fixtures/{mine['id']}/finish", headers=manager_with_club)
    assert finished.status_code == 200
    detail = finished.json()
    assert detail["played"] is True and detail["live"] is False
    assert (detail["home_goals"], detail["away_goals"]) == goals_of(detail)
    assert sum(row["played"] for row in client.get("/seasons/current/standings").json()) == 4

    again = client.post(f"/fixtures/{mine['id']}/finish", headers=manager_with_club)
    assert again.status_code == 200
    assert again.json()["home_goals"] == detail["home_goals"]


def test_next_round_finishes_abandoned_match(client, manager_with_club, live_match):
    mine, _, _ = live_match
    client.post("/seasons/current/rounds/play", headers=manager_with_club)
    detail = client.get(f"/fixtures/{mine['id']}").json()
    assert detail["played"] is True and detail["live"] is False
    assert (detail["home_goals"], detail["away_goals"]) == goals_of(detail)


def test_change_mentality_during_match(client, manager_with_club, live_match):
    mine, side, _ = live_match
    url = f"/fixtures/{mine['id']}"
    before = client.get(url).json()

    after = client.post(f"{url}/mentality", json={"mentality": "attack", "second": 60}, headers=manager_with_club)
    assert after.status_code == 200
    after = after.json()
    switch = next(e for e in after["events"] if e["type"] == "mentality" and e["side"] == side)
    assert switch["style"] == "attack" and switch["second"] >= 60
    past = [e for e in before["events"] if e["second"] < switch["second"]]
    assert past == [e for e in after["events"] if e["second"] < switch["second"]]
    assert client.get(url).json() == after

    second = client.post(f"{url}/mentality", json={"mentality": "defense", "second": 150}, headers=manager_with_club)
    second = second.json()
    mine_changes = [e["style"] for e in second["events"] if e["type"] == "mentality" and e["side"] == side]
    assert mine_changes == ["attack", "defense"]
    boundary = [e for e in second["events"] if e["type"] == "mentality" and e["side"] == side][-1]["second"]
    assert [e for e in after["events"] if e["second"] < boundary] == [
        e for e in second["events"] if e["second"] < boundary
    ]


def test_change_mentality_rules(client, manager_with_club, login, live_match):
    mine, _, fixtures = live_match
    url = f"/fixtures/{mine['id']}/mentality"
    body = {"mentality": "attack", "second": 100}
    assert client.post(url, json=body).status_code == 401
    assert client.post(url, json=body, headers=login("drugi_menadzer")).status_code == 403
    assert client.post(url, json={"mentality": "x", "second": 1}, headers=manager_with_club).status_code == 422
    assert client.post(url, json={"mentality": "attack", "second": 240}, headers=manager_with_club).status_code == 422
    assert client.post("/fixtures/999/mentality", json=body, headers=manager_with_club).status_code == 404

    assert client.post(url, json=body, headers=manager_with_club).status_code == 200
    earlier = {"mentality": "defense", "second": 50}
    assert client.post(url, json=earlier, headers=manager_with_club).status_code == 409

    client.post(f"/fixtures/{mine['id']}/finish", headers=manager_with_club)
    assert client.post(url, json=body, headers=manager_with_club).status_code == 409
    other = next(f for f in fixtures if f["id"] != mine["id"])
    assert client.post(f"/fixtures/{other['id']}/finish", headers=manager_with_club).status_code == 403


def test_scorers_match_the_goals(client, login):
    headers = login()
    client.post("/seasons", headers=headers)
    assert client.get("/seasons/current/scorers").json() == []

    goals = assists = 0
    for _ in range(3):
        for fixture in client.post("/seasons/current/rounds/play", headers=headers).json():
            for event in client.get(f"/fixtures/{fixture['id']}").json()["events"]:
                if event["type"] == "attack" and event["outcome"] == "goal":
                    goals += 1
                    path = event["path"]
                    assists += event["style"] != "penalty" and len(path) > 1 and path[-2] != event["slot"]

    rows = client.get("/seasons/current/scorers?limit=100").json()
    assert sum(row["goals"] for row in rows) == goals
    assert sum(row["assists"] for row in rows) == assists
    assert [row["position"] for row in rows] == list(range(1, len(rows) + 1))
    keys = [(-row["goals"], -row["assists"]) for row in rows]
    assert keys == sorted(keys)
    assert len(client.get("/seasons/current/scorers?limit=3").json()) == 3


def test_live_match_does_not_reveal_scorers(client, manager_with_club, live_match):
    mine, _, fixtures = live_match
    other = next(f for f in fixtures if f["id"] != mine["id"])
    rows = client.get("/seasons/current/scorers?limit=100").json()
    assert sum(row["goals"] for row in rows) == other["home_goals"] + other["away_goals"]


def test_similar_kits_send_away_team_in_reserve_kit(client, db_session, live_match):
    mine, _, _ = live_match
    db_session.get(Club, mine["home_club"]["id"]).color = "red"
    db_session.get(Club, mine["away_club"]["id"]).color = "maroon"
    db_session.commit()
    detail = client.get(f"/fixtures/{mine['id']}").json()
    assert (detail["home_kit"], detail["away_kit"]) == ("#DC2626", "#FFFFFF")
    assert detail["away_club"]["kit"] == "#7F1D1D"


def test_match_remembers_place_and_lower_rating(client, manager_with_club):
    club = client.get("/me/club", headers=manager_with_club).json()
    picked = pick_lineup(club["players"], {"GK": 1, "DF": 2, "MF": 1, "FW": 1})
    picked[1]["position"], picked[3]["position"] = "MF", "DF"
    client.put("/me/lineup", json={"formation": "2-1-1", "players": picked}, headers=manager_with_club)
    client.post("/seasons", headers=manager_with_club)
    fixtures = client.post("/seasons/current/rounds/play", headers=manager_with_club).json()
    mine = next(f for f in fixtures if club["id"] in (f["home_club"]["id"], f["away_club"]["id"]))
    side = "home" if mine["home_club"]["id"] == club["id"] else "away"

    before = client.get(f"/fixtures/{mine['id']}").json()
    entry = next(e for e in before[f"{side}_lineup"] if e["player_id"] == picked[1]["id"])
    rating = next(p["rating"] for p in club["players"] if p["id"] == picked[1]["id"])
    assert (entry["position"], entry["rating"]) == ("MF", rating - 3)

    body = {"mentality": "attack", "second": 100}
    after = client.post(f"/fixtures/{mine['id']}/mentality", json=body, headers=manager_with_club).json()
    early = [e for e in before["events"] if e["second"] < 95]
    assert after["events"][:len(early)] == early
    for old, new in zip(before[f"{side}_lineup"], after[f"{side}_lineup"]):
        assert {**new, "fitness_end": None} == {**old, "fitness_end": None}


def test_fitness_drops_in_match_and_recovers_after_it(client, manager_with_club, live_match):
    mine, side, _ = live_match
    url = f"/fixtures/{mine['id']}"
    before = client.get(url).json()[f"{side}_lineup"]
    assert all(entry["fitness"] == 100 for entry in before)
    assert sorted(entry["fitness_end"] for entry in before) == [66, 70, 70, 70, 90]
    players = client.get("/me/club", headers=manager_with_club).json()["players"]
    assert all(player["fitness"] == 100 for player in players)

    body = {"mentality": "attack", "second": 120}
    after = client.post(f"{url}/mentality", json=body, headers=manager_with_club).json()[f"{side}_lineup"]
    assert sum(e["fitness_end"] for e in after) < sum(e["fitness_end"] for e in before)

    client.post(f"{url}/finish", headers=manager_with_club)
    client.post(f"{url}/finish", headers=manager_with_club)
    players = client.get("/me/club", headers=manager_with_club).json()["players"]
    fitness = {player["id"]: player["fitness"] for player in players}
    for entry in after:
        assert fitness.pop(entry["player_id"]) == min(100, entry["fitness_end"] + 20)
    assert set(fitness.values()) == {100}


def test_next_round_starts_with_recovered_fitness(client, manager_with_club, live_match):
    _, _, fixtures = live_match
    other = next(f for f in fixtures if not f["live"])
    club = client.get(f"/clubs/{other['home_club']['id']}").json()
    assert min(player["fitness"] for player in club["players"]) < 100
    client.post("/seasons/current/rounds/play", headers=manager_with_club)
    players = client.get("/me/club", headers=manager_with_club).json()["players"]
    assert min(player["fitness"] for player in players) < 100
