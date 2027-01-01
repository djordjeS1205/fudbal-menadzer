from tests.conftest import pick_lineup


def test_list_clubs(client):
    clubs = client.get("/clubs").json()
    assert len(clubs) == 4
    assert all(not club["has_manager"] for club in clubs)
    assert all(club["kit"] == "#FFFFFF" for club in clubs)


def test_get_club_and_missing_club(client):
    club_id = client.get("/clubs").json()[0]["id"]
    club = client.get(f"/clubs/{club_id}").json()
    assert len(club["players"]) == 12
    assert club["players"][0]["position"] == "GK"
    assert client.get("/clubs/999").status_code == 404


def test_my_club_before_choosing(client, login):
    assert client.get("/me/club", headers=login()).status_code == 404


def test_take_club(client, login):
    headers = login()
    club_id = client.get("/clubs").json()[0]["id"]

    response = client.post("/me/club", json={"club_id": club_id}, headers=headers)
    assert response.status_code == 200
    assert response.json()["manager"] == "menadzer"
    assert len(client.get("/clubs/free").json()) == 3

    again = client.post("/me/club", json={"club_id": club_id}, headers=headers)
    assert again.status_code == 400


def test_take_club_already_taken(client, login):
    club_id = client.get("/clubs").json()[0]["id"]
    client.post("/me/club", json={"club_id": club_id}, headers=login("prvi"))
    response = client.post("/me/club", json={"club_id": club_id}, headers=login("drugi"))
    assert response.status_code == 409


def test_formations(client):
    formations = {f["name"]: f["requirements"] for f in client.get("/formations").json()}
    assert len(formations) == 5
    assert formations["3-1"] == {"GK": 1, "DF": 3, "MF": 0, "FW": 1}


def test_lineup_automatic_by_default(client, manager_with_club):
    lineup = client.get("/me/lineup", headers=manager_with_club).json()
    assert lineup["automatic"] is True
    assert lineup["formation"] is None
    assert len(lineup["players"]) == 5


def test_save_valid_lineup(client, manager_with_club):
    players = client.get("/me/club", headers=manager_with_club).json()["players"]
    picked = pick_lineup(players, {"GK": 1, "DF": 2, "MF": 1, "FW": 1})

    response = client.put(
        "/me/lineup",
        json={"formation": "2-1-1", "players": picked},
        headers=manager_with_club,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["automatic"] is False
    assert body["formation"] == "2-1-1"
    assert sorted(p["id"] for p in body["players"]) == sorted(p["id"] for p in picked)


def test_lineup_wrong_formation(client, manager_with_club):
    players = client.get("/me/club", headers=manager_with_club).json()["players"]
    picked = pick_lineup(players, {"GK": 1, "DF": 2, "MF": 1, "FW": 1})

    response = client.put(
        "/me/lineup",
        json={"formation": "3-1", "players": picked},
        headers=manager_with_club,
    )
    assert response.status_code == 422
    assert "3-1" in response.json()["detail"]


def test_lineup_with_foreign_player(client, manager_with_club):
    my_players = client.get("/me/club", headers=manager_with_club).json()["players"]
    other_club_id = client.get("/clubs/free").json()[0]["id"]
    other_players = client.get(f"/clubs/{other_club_id}").json()["players"]

    picked = pick_lineup(my_players, {"GK": 1, "DF": 2, "MF": 1}) + [{"id": other_players[-1]["id"], "position": "FW"}]
    response = client.put(
        "/me/lineup",
        json={"formation": "2-1-1", "players": picked},
        headers=manager_with_club,
    )
    assert response.status_code == 422
    assert "nisu u vasem klubu" in response.json()["detail"]


def test_lineup_needs_five_ids(client, manager_with_club):
    response = client.put(
        "/me/lineup",
        json={"formation": "2-1-1", "players": [{"id": i, "position": "DF"} for i in (1, 2, 3, 4)]},
        headers=manager_with_club,
    )
    assert response.status_code == 422


def test_out_of_position_player_gets_lower_rating(client, manager_with_club):
    players = client.get("/me/club", headers=manager_with_club).json()["players"]
    picked = pick_lineup(players, {"GK": 1, "DF": 2, "MF": 1, "FW": 1})
    picked[1]["position"], picked[4]["position"] = "FW", "DF"
    body = {"formation": "2-1-1", "players": picked}

    response = client.put("/me/lineup", json=body, headers=manager_with_club)
    assert response.status_code == 200
    saved = {p["id"]: p for p in client.get("/me/lineup", headers=manager_with_club).json()["players"]}
    moved = saved[picked[1]["id"]]
    assert (moved["position"], moved["lineup_position"]) == ("DF", "FW")
    assert moved["lineup_rating"] == moved["rating"] - 5


def test_goalkeeper_cannot_play_in_the_field(client, manager_with_club):
    players = client.get("/me/club", headers=manager_with_club).json()["players"]
    picked = pick_lineup(players, {"GK": 1, "DF": 2, "MF": 1, "FW": 1})
    picked[0]["position"], picked[1]["position"] = "DF", "GK"
    body = {"formation": "2-1-1", "players": picked}
    response = client.put("/me/lineup", json=body, headers=manager_with_club)
    assert response.status_code == 422
    assert "Golman" in response.json()["detail"]
