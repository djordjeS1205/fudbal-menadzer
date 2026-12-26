def test_no_season_yet(client):
    assert client.get("/seasons/current").status_code == 404


def test_create_season_requires_login(client):
    assert client.post("/seasons").status_code == 401


def test_create_season(client, login):
    headers = login()
    response = client.post("/seasons", headers=headers)
    assert response.status_code == 201
    season = response.json()
    assert season["year"] == 2026
    assert season["total_rounds"] == 6
    assert season["current_round"] == 1
    assert season["finished"] is False

    assert client.post("/seasons", headers=headers).status_code == 409


def test_round_fixtures_before_play(client, login):
    client.post("/seasons", headers=login())
    fixtures = client.get("/seasons/current/rounds/1").json()
    assert len(fixtures) == 2
    assert all(f["played"] is False and f["home_goals"] is None for f in fixtures)
    assert client.get("/seasons/current/rounds/99").status_code == 404


def test_play_round(client, login):
    headers = login()
    client.post("/seasons", headers=headers)

    response = client.post("/seasons/current/rounds/play", headers=headers)
    assert response.status_code == 200
    fixtures = response.json()
    assert len(fixtures) == 2
    assert all(f["played"] is True and f["home_goals"] is not None for f in fixtures)
    assert client.get("/seasons/current").json()["current_round"] == 2


def test_fixture_events_match_score(client, login):
    headers = login()
    client.post("/seasons", headers=headers)
    fixtures = client.post("/seasons/current/rounds/play", headers=headers).json()

    for fixture in fixtures:
        detail = client.get(f"/fixtures/{fixture['id']}").json()
        goals = [e for e in detail["events"] if e["type"] == "attack" and e["outcome"] == "goal"]
        home_goals = sum(e["side"] == "home" for e in goals)
        away_goals = sum(e["side"] == "away" for e in goals)
        assert (home_goals, away_goals) == (detail["home_goals"], detail["away_goals"])
        seconds = [e["second"] for e in detail["events"]]
        assert seconds == sorted(seconds)

    assert client.get("/fixtures/999").status_code == 404


def test_standings_after_round(client, login):
    headers = login()
    client.post("/seasons", headers=headers)
    client.post("/seasons/current/rounds/play", headers=headers)

    standings = client.get("/seasons/current/standings").json()
    assert len(standings) == 4
    assert [row["position"] for row in standings] == [1, 2, 3, 4]
    assert sum(row["played"] for row in standings) == 4
    points = [row["points"] for row in standings]
    assert points == sorted(points, reverse=True)


def test_my_fixtures(client, manager_with_club):
    client.post("/seasons", headers=manager_with_club)
    fixtures = client.get("/me/fixtures", headers=manager_with_club).json()
    assert len(fixtures) == 6
    assert [f["round"] for f in fixtures] == [1, 2, 3, 4, 5, 6]


def test_full_season_and_new_season(client, login):
    headers = login()
    season_id = client.post("/seasons", headers=headers).json()["id"]

    for _ in range(6):
        assert client.post("/seasons/current/rounds/play", headers=headers).status_code == 200

    assert client.get("/seasons/current").json()["finished"] is True
    assert client.post("/seasons/current/rounds/play", headers=headers).status_code == 409

    new_season = client.post("/seasons", headers=headers)
    assert new_season.status_code == 201
    assert new_season.json()["year"] == 2027

    old_standings = client.get(f"/seasons/{season_id}/standings").json()
    assert all(row["played"] == 6 for row in old_standings)

def test_fixture_detail_has_scenario_and_lineups(client, login):
    headers = login()
    client.post("/seasons", headers=headers)
    fixture = client.post("/seasons/current/rounds/play", headers=headers).json()[0]

    detail = client.get(f"/fixtures/{fixture['id']}").json()
    attacks = [e for e in detail["events"] if e["type"] == "attack"]
    assert 62 <= len(attacks) <= 90
    assert all(e["path"] and e["outcome"] for e in attacks)
    for event in attacks:
        if event["outcome"] in ("blocked", "saved"):
            assert event["ball_to"] is not None
        assert event["ball_to"] in (None, "keeper", "mate", "rival", "corner", "kick_in")

    for lineup in (detail["home_lineup"], detail["away_lineup"]):
        assert [entry["slot"] for entry in lineup] == [0, 1, 2, 3, 4]
        assert lineup[0]["position"] == "GK"