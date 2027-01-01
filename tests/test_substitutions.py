import random

import pytest

from app.core.match_engine import simulate_match
from tests.factories import FakePlayer, make_team
from tests.test_api_match import live_match


def play(seed, substitutions=(), changes=()):
    return simulate_match(
        make_team(), make_team(), random.Random(seed), "control", "control",
        changes=changes, substitutions=substitutions,
    )


def ball_was_out(before):
    return before is None or before.outcome in ("goal", "missed") or before.ball_to in ("corner", "kick_in")


def test_substitution_waits_for_stoppage_and_keeps_the_past():
    waits = []
    for seed in range(200):
        fresh = FakePlayer("FW", 20)
        plain, changed = play(seed), play(seed, [(70, "home", 4, fresh)])
        [done] = changed.substitutions
        assert done.source is fresh and done.second >= 70
        waits.append(done.second - 70)
        assert [e for e in plain.events if e.second < done.second] == [
            e for e in changed.events if e.second < done.second
        ]
        if done.second != 120:
            attacks = [e for e in changed.events if e.type == "attack" and e.second < done.second]
            assert ball_was_out(attacks[-1])
    assert sum(waits) / len(waits) < 20


def test_fitness_of_both_players():
    result = play(3, [(0, "home", 4, FakePlayer("FW", 12, 80))])
    assert result.substitutions[0].second == 0
    assert result.home_fitness[4] == 100
    assert result.substitutions[0].fitness == pytest.approx(50)


def test_excluded_player_is_replaced_only_after_return():
    checked = 0
    for seed in range(400):
        exclusion = next((e for e in play(seed).events if e.type == "exclusion" and e.second < 200), None)
        if exclusion is None:
            continue
        request = (exclusion.second, exclusion.team, exclusion.slot, FakePlayer("MF", 12))
        for done in play(seed, [request]).substitutions:
            assert done.second >= exclusion.second + 15
            checked += 1
    assert checked > 50


def test_fresh_legs_help():
    def points(bench):
        total = 0
        for seed in range(2500):
            tired = [FakePlayer(p.position, 12, 60) for p in make_team()]
            request = [(60, "home", 3, FakePlayer("MF", 12)), (60, "home", 4, FakePlayer("FW", 12))]
            result = simulate_match(tired, make_team(), random.Random(seed), substitutions=request if bench else [])
            total += 3 * (result.home_goals > result.away_goals) + (result.home_goals == result.away_goals)
        return total / 2500

    assert points(True) > points(False) + 0.05


def squad_of(client, headers, detail, side):
    players = client.get("/me/club", headers=headers).json()["players"]
    starters = {entry["player_id"] for entry in detail[f"{side}_lineup"]}
    return [p for p in players if p["id"] not in starters]


def test_substitution_rules(client, manager_with_club, login, live_match):
    mine, side, _ = live_match
    url = f"/fixtures/{mine['id']}"
    detail = client.get(url).json()
    lineup = detail[f"{side}_lineup"]
    bench = squad_of(client, manager_with_club, detail, side)
    field = [p for p in bench if p["position"] != "GK"]
    keeper = next(p for p in bench if p["position"] == "GK")

    def change(out, player, second, headers=manager_with_club):
        body = {"player_out": out, "player_in": player, "second": second}
        return client.post(f"{url}/substitution", json=body, headers=headers)

    assert change(lineup[1]["player_id"], field[0]["id"], 1, login("drugi")).status_code == 403
    assert change(lineup[0]["player_id"], field[0]["id"], 1).status_code == 409
    assert change(lineup[1]["player_id"], keeper["id"], 1).status_code == 409
    assert change(lineup[1]["player_id"], lineup[2]["player_id"], 1).status_code == 409
    assert change(field[0]["id"], field[1]["id"], 1).status_code == 409
    rival = detail["away_lineup" if side == "home" else "home_lineup"][1]["player_id"]
    assert change(lineup[1]["player_id"], rival, 1).status_code == 404

    first = change(lineup[1]["player_id"], field[0]["id"], 1).json()["substitutions"]
    replaced = change(lineup[1]["player_id"], field[1]["id"], 1).json()["substitutions"]
    assert [s["player_id"] for s in first] == [field[0]["id"]]
    assert [s["player_id"] for s in replaced] == [field[1]["id"]]
    cancelled = change(lineup[1]["player_id"], None, 1).json()
    assert cancelled["substitutions"] == [] and cancelled["events"] == detail["events"]

    for slot, player in ((1, field[0]), (2, field[1]), (3, field[2])):
        assert change(lineup[slot]["player_id"], player["id"], 2).status_code == 200
    assert change(lineup[4]["player_id"], field[3]["id"], 2).status_code == 409
    assert change(field[0]["id"], lineup[1]["player_id"], 239).status_code == 409
    assert change(lineup[4]["player_id"], field[3]["id"], 100).status_code == 409


def test_tactic_and_substitution_work_together(client, manager_with_club, live_match):
    mine, side, _ = live_match
    url = f"/fixtures/{mine['id']}"
    detail = client.get(url).json()
    player = next(p for p in squad_of(client, manager_with_club, detail, side) if p["position"] == "FW")
    out = detail[f"{side}_lineup"][4]["player_id"]

    tactic = client.post(f"{url}/mentality", json={"mentality": "attack", "second": 4}, headers=manager_with_club).json()
    body = {"player_out": out, "player_in": player["id"], "second": 5}
    changed = client.post(f"{url}/substitution", json=body, headers=manager_with_club).json()
    [entry] = changed["substitutions"]
    assert entry["second"] >= 5
    assert [e for e in tactic["events"] if e["second"] < entry["second"]] == [
        e for e in changed["events"] if e["second"] < entry["second"]
    ]
    assert any(e["type"] == "mentality" and e["side"] == side and e["style"] == "attack" for e in changed["events"])

    later = client.post(f"{url}/mentality", json={"mentality": "defense", "second": 200}, headers=manager_with_club).json()
    assert later["substitutions"][0]["second"] == entry["second"]


def test_goals_and_recovery_after_substitution(client, manager_with_club):
    client.post("/seasons", headers=manager_with_club)
    club_id = client.get("/me/club", headers=manager_with_club).json()["id"]
    expected = {}
    for _ in range(6):
        fixtures = client.post("/seasons/current/rounds/play", headers=manager_with_club).json()
        mine = next(f for f in fixtures if f["live"])
        side = "home" if mine["home_club"]["id"] == club_id else "away"
        url = f"/fixtures/{mine['id']}"
        detail = client.get(url).json()
        out = detail[f"{side}_lineup"][4]["player_id"]
        player = next(p for p in squad_of(client, manager_with_club, detail, side) if p["position"] == "FW")
        body = {"player_out": out, "player_in": player["id"], "second": 3}
        client.post(f"{url}/substitution", json=body, headers=manager_with_club)
        detail = client.post(f"{url}/finish", headers=manager_with_club).json()
        [entry] = detail["substitutions"]
        for e in detail["events"]:
            if e["type"] == "attack" and e["outcome"] == "goal" and e["side"] == side:
                scorer = detail[f"{side}_lineup"][e["slot"]]["player_id"]
                if e["slot"] == 4 and e["second"] >= entry["second"]:
                    scorer = player["id"]
                expected[scorer] = expected.get(scorer, 0) + 1
        players = {p["id"]: p["fitness"] for p in client.get("/me/club", headers=manager_with_club).json()["players"]}
        share = (240 - entry["second"]) / 240
        assert players[player["id"]] == min(100, round(entry["fitness_end"] + 20 + 15 * (1 - share)))
    rows = client.get("/seasons/current/scorers?limit=100").json()
    assert {r["player_id"]: r["goals"] for r in rows if r["club"]["id"] == club_id and r["goals"]} == expected
