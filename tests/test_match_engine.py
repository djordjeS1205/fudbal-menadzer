import random

from app.core.lineup import LineupPlayer
from app.core.match_engine import simulate_match, HALF_SECONDS
from app.core.mentality import MENTALITIES, mentality_at_half_time, mentality_before_match
from tests.factories import FakePlayer, make_team


SHOTS = ("goal", "saved", "missed", "blocked")


def run_many(home, away, n=2000, seed=1):
    rng = random.Random(seed)
    return [simulate_match(home, away, rng) for _ in range(n)]


def test_same_seed_gives_same_match():
    first = simulate_match(make_team(), make_team(), random.Random(42))
    second = simulate_match(make_team(), make_team(), random.Random(42))
    assert (first.home_goals, first.away_goals) == (second.home_goals, second.away_goals)
    assert first.events == second.events


def test_only_known_event_types():
    for result in run_many(make_team(), make_team(), n=200):
        assert {e.type for e in result.events} <= {"attack", "free_kick", "exclusion"}


def test_events_are_in_order_and_inside_match_time():
    for result in run_many(make_team(), make_team(), n=200):
        seconds = [e.second for e in result.events]
        assert seconds == sorted(seconds)
        assert all(0 <= s < 2 * HALF_SECONDS for s in seconds)


def test_average_goals_is_realistic():
    results = run_many(make_team(), make_team())
    average = sum(r.home_goals + r.away_goals for r in results) / len(results)
    assert 4.0 <= average <= 6.0


def test_stronger_team_wins_more_often():
    results = run_many(make_team(rating=15), make_team(rating=10))
    wins = sum(r.home_goals > r.away_goals for r in results)
    losses = sum(r.home_goals < r.away_goals for r in results)
    assert wins > 0.6 * len(results)
    assert losses > 0


def test_formations_are_balanced():
    points = []
    for formation in [(2, 1, 1), (1, 2, 1), (1, 1, 2), (2, 0, 2), (3, 0, 1)]:
        results = run_many(make_team(formation), make_team((2, 1, 1)), n=3000)
        total = sum(3 if r.home_goals > r.away_goals else r.home_goals == r.away_goals for r in results)
        points.append(total / len(results))
    assert max(points) - min(points) < 0.25

def attack_times(result):
    return [e.second for e in result.events if e.type == "attack"]


def test_actions_follow_each_other():
    for result in run_many(make_team(), make_team(), n=200):
        times = attack_times(result)
        assert 62 <= len(times) <= 90
        assert all(b > a for a, b in zip(times, times[1:]))
        assert times[0] == 0
        assert HALF_SECONDS in times


def test_action_durations():
    for result in run_many(make_team(), make_team(), n=200):
        times = attack_times(result) + [2 * HALF_SECONDS]
        for start, end in zip(times, times[1:]):
            if end == HALF_SECONDS or end == 2 * HALF_SECONDS:
                assert 0 < end - start <= 11.2
            else:
                assert 2.19 <= end - start <= 7.91


def test_no_action_crosses_half_time():
    for result in run_many(make_team(), make_team(), n=200):
        first_half = [t for t in attack_times(result) if t < HALF_SECONDS]
        assert HALF_SECONDS - first_half[-1] <= 11.2


def test_attack_outcomes_match_score():
    for result in run_many(make_team(), make_team(), n=200):
        for side, goals in (("home", result.home_goals), ("away", result.away_goals)):
            scored = [e for e in result.events if e.type == "attack" and e.team == side and e.outcome == "goal"]
            assert len(scored) == goals


def test_attack_paths_use_field_slots():
    for result in run_many(make_team(), make_team(), n=200):
        for event in result.events:
            if event.type != "attack":
                continue
            assert event.outcome in {"lost", "kept", "foul", "missed", "saved", "blocked", "goal", "penalty"}
            assert event.style in {"build", "counter", "wing", "long", "rebound", "corner", "breakaway", "penalty"}
            assert 1 <= len(event.path) <= 4
            assert all(1 <= slot <= 4 for slot in event.path)
            assert all(a != b for a, b in zip(event.path, event.path[1:]))
            caught_corner = event.style == "corner" and event.outcome == "lost" and event.ball_to == "keeper"
            assert event.slot == 0 if caught_corner else 1 <= event.slot <= 4
            if event.outcome not in ("lost", "foul", "penalty"):
                assert event.path[-1] == event.slot


def test_lineups_are_returned_in_slot_order():
    result = simulate_match(make_team((3, 0, 1)), make_team((1, 2, 1)), random.Random(5))
    assert len(result.home_lineup) == 5 and len(result.away_lineup) == 5
    assert result.home_lineup[0].position == "GK"
    assert all(p.position != "GK" for p in result.home_lineup[1:])
    assert [p.position for p in result.home_lineup[1:]] == ["DF", "DF", "DF", "FW"]

def test_excluded_player_takes_no_part():
    checked = 0
    for result in run_many(make_team(), make_team(), n=300):
        exclusions = [e for e in result.events if e.type == "exclusion"]
        for exclusion in exclusions:
            assert 1 <= exclusion.slot <= 4
            for event in result.events:
                if event.type != "attack" or not (exclusion.second <= event.second < exclusion.second + 15):
                    continue
                checked += 1
                if event.team == exclusion.team:
                    assert exclusion.slot not in event.path
                    if event.outcome not in ("lost", "foul", "penalty"):
                        assert event.slot != exclusion.slot
                elif event.outcome in ("lost", "foul", "penalty"):
                    assert event.slot != exclusion.slot
    assert checked > 0

def test_possession_follows_the_ball():
    for result in run_many(make_team(), make_team(), n=300):
        attacks = [e for e in result.events if e.type == "attack"]
        exclusions = [e for e in result.events if e.type == "exclusion"]
        free_kicks = {e.second: e for e in result.events if e.type == "free_kick"}

        def excluded(team, slot, second):
            return any(
                e.team == team and e.slot == slot and e.second <= second < e.second + 15
                for e in exclusions
            )

        for previous, current in zip(attacks, attacks[1:]):
            if current.second == HALF_SECONDS:
                continue
            if previous.outcome == "foul":
                assert current.team == previous.team
                assert current.style != "counter"
                assert current.path[0] == free_kicks[previous.second].path[-1]
            elif previous.outcome == "penalty":
                assert current.team == previous.team
                assert current.style == "penalty"
            elif previous.outcome == "kept":
                assert current.team == previous.team
                assert current.style != "counter"
                if previous.ball_to is None and not excluded(current.team, previous.slot, current.second):
                    assert current.path[0] == previous.slot
            elif previous.ball_to in ("rival", "corner", "kick_in"):
                assert current.team == previous.team
            else:
                assert current.team != previous.team
            if previous.ball_to == "rival":
                assert current.style == "rebound"
            elif current.style == "breakaway":
                assert previous.ball_to not in ("corner", "kick_in")
            else:
                assert current.style != "rebound"
            if previous.outcome == "blocked" and previous.ball_to == "mate":
                assert current.style in ("counter", "breakaway")
            assert (current.style == "penalty") == (previous.outcome == "penalty")
            assert (current.style == "corner") == (previous.ball_to == "corner")
            if previous.ball_to == "kick_in":
                assert len(current.path) >= 2
            if previous.ball_to == "keeper" and previous.outcome == "lost":
                assert current.style != "counter"
            elif previous.outcome == "lost":
                if previous.style != "corner":
                    assert current.style in ("counter", "breakaway")
                if not excluded(current.team, previous.slot, current.second):
                    assert current.path[0] == previous.slot

def test_turnovers_are_minority():
    attacks = [e for r in run_many(make_team(), make_team(), n=300) for e in r.events if e.type == "attack"]
    lost = sum(e.outcome == "lost" for e in attacks) / len(attacks)
    kept = sum(e.outcome == "kept" for e in attacks) / len(attacks)
    assert lost < 0.3
    assert kept > 0.35

def fouls_with_followups(result):
    for index, event in enumerate(result.events):
        if event.type == "attack" and event.outcome == "foul":
            yield event, result.events[index + 1], result.events[index + 2]


def test_foul_gives_free_kick_to_fouled_team():
    checked = 0
    for result in run_many(make_team(), make_team(), n=300):
        for foul, free_kick, exclusion in fouls_with_followups(result):
            checked += 1
            assert free_kick.type == "free_kick"
            assert free_kick.second == foul.second and free_kick.team == foul.team
            assert free_kick.path[0] == foul.path[-1]
            assert 2 <= len(free_kick.path) <= 3
            assert all(1 <= slot <= 4 for slot in free_kick.path)
    assert checked > 0


def test_fouler_is_excluded_when_the_foul_ends():
    for result in run_many(make_team(), make_team(), n=300):
        times = attack_times(result)
        for foul, _, exclusion in fouls_with_followups(result):
            assert exclusion.type == "exclusion"
            assert 5.09 <= exclusion.second - foul.second <= 5.91
            assert exclusion.second in times
            assert exclusion.team != foul.team
            assert exclusion.slot == foul.slot


def test_exclusions_only_come_from_fouls_and_do_not_overlap():
    for result in run_many(make_team(), make_team(), n=300):
        fouls = [e for e in result.events if e.type == "attack" and e.outcome == "foul"]
        exclusions = [e for e in result.events if e.type == "exclusion"]
        penalties = [e for e in result.events if e.type == "attack" and e.outcome == "penalty"]
        assert len(fouls) <= len(exclusions) <= len(fouls) + len(penalties)
        for side in ("home", "away"):
            starts = [e.second for e in exclusions if e.team == side]
            assert all(b - a >= 15 for a, b in zip(starts, starts[1:]))


def test_about_one_exclusion_per_match():
    results = run_many(make_team(), make_team(), n=2000)
    average = sum(e.type == "exclusion" for r in results for e in r.events) / len(results)
    assert 0.6 <= average <= 1.3


def test_shots_and_turnovers_per_match():
    results = run_many(make_team(), make_team(), n=2000)
    attacks = [e for r in results for e in r.events if e.type == "attack"]
    shots = sum(e.outcome in SHOTS for e in attacks) / len(results)
    lost = sum(e.outcome == "lost" for e in attacks) / len(results)
    assert 19 <= shots <= 24
    assert 11 <= lost <= 16


def test_ball_after_shot_follows_agreed_shares():
    attacks = [e for r in run_many(make_team(), make_team(), n=2000) for e in r.events if e.type == "attack"]
    shots = [e for e in attacks if e.outcome in SHOTS]
    blocked = [e for e in shots if e.outcome == "blocked"]
    saved = [e for e in shots if e.outcome == "saved"]
    assert abs(len(blocked) / len(shots) - 0.20) < 0.02
    for events, shares in (
        (blocked, {"out": 0.35, "rival": 0.30, "mate": 0.35}),
        (saved, {"keeper": 0.50, "mate": 0.20, "rival": 0.15, "out": 0.15}),
    ):
        places = ["out" if e.ball_to in ("corner", "kick_in") else e.ball_to for e in events]
        assert set(places) == set(shares)
        for place, share in shares.items():
            assert abs(places.count(place) / len(places) - share) < 0.03
    assert all(e.ball_to is None for e in attacks if e.outcome in ("goal", "missed", "foul"))


def test_corners_and_kick_ins():
    results = run_many(make_team(), make_team(), n=3000)
    attacks = [e for r in results for e in r.events if e.type == "attack"]
    corners = [e for e in attacks if e.style == "corner"]
    kick_ins = [e for e in attacks if e.ball_to == "kick_in"]
    assert 1.2 <= len(corners) / len(results) <= 2.5
    assert 2.5 <= len(kick_ins) / len(results) <= 4.5
    assert 0.10 <= sum(e.outcome == "goal" for e in corners) / len(corners) <= 0.15
    assert all(len(e.path) == 2 for e in corners)


def test_breakaways_are_rare_but_dangerous():
    results = run_many(make_team(), make_team(), n=4000)
    attacks = [e for r in results for e in r.events if e.type == "attack"]
    breakaways = [e for e in attacks if e.style == "breakaway" and e.outcome != "penalty"]
    assert 0.6 <= len(breakaways) / len(results) <= 1.4
    assert 0.52 <= sum(e.outcome == "goal" for e in breakaways) / len(breakaways) <= 0.62
    assert {e.outcome for e in breakaways} == {"goal", "saved", "missed"}
    assert all(len(e.path) >= 2 for e in breakaways)


def test_penalties():
    results = run_many(make_team(), make_team(), n=6000)
    fouls = kicks = goals = excluded = 0
    for result in results:
        exclusions = {(e.second, e.slot) for e in result.events if e.type == "exclusion"}
        attacks = [e for e in result.events if e.type == "attack"]
        for foul, kick in zip(attacks, attacks[1:]):
            if foul.outcome == "penalty":
                fouls += 1
                excluded += (kick.second, foul.slot) in exclusions
                assert foul.style in ("counter", "breakaway", "wing")
                assert kick.style == "penalty" and len(kick.path) == 1
                goals += kick.outcome == "goal"
        kicks += sum(e.style == "penalty" for e in attacks)
    assert fouls == kicks
    assert 0.2 <= kicks / len(results) <= 0.45
    assert 0.70 <= goals / kicks <= 0.80
    assert 0.50 <= excluded / fouls <= 0.68


def test_best_player_takes_the_penalty():
    team = make_team()
    team[3].rating = 20
    for result in run_many(team, make_team(), n=300):
        excluded = [e for e in result.events if e.type == "exclusion" and e.team == "home"]
        for event in result.events:
            if event.style != "penalty" or event.team != "home":
                continue
            if not any(e.second <= event.second < e.second + 15 for e in excluded):
                assert result.home_lineup[event.slot].rating == 20


def mentality_points(name, rival, n=1500):
    rng = random.Random(4)
    points = goals = 0
    for index in range(n):
        if index % 2:
            result = simulate_match(make_team(), make_team(), rng, name, rival)
            mine, theirs = result.home_goals, result.away_goals
        else:
            result = simulate_match(make_team(), make_team(), rng, rival, name)
            mine, theirs = result.away_goals, result.home_goals
        points += 3 if mine > theirs else mine == theirs
        goals += mine + theirs
    return points / n, goals / n


def test_no_mentality_is_dominant():
    averages = {}
    goals = {}
    for name in MENTALITIES:
        rows = [mentality_points(name, rival) for rival in MENTALITIES]
        averages[name] = sum(p for p, _ in rows) / len(rows)
        goals[name] = sum(g for _, g in rows) / len(rows)
    assert max(averages.values()) - min(averages.values()) < 0.15
    assert goals["attack"] > goals["control"] > goals["defense"]
    assert 4.1 <= sum(goals.values()) / 3 <= 5.3


def test_mentality_rules_for_automatic_teams():
    assert mentality_before_match(15, 12) == "attack"
    assert mentality_before_match(12, 12.5) == "control"
    assert mentality_before_match(10, 13) == "defense"
    assert mentality_at_half_time("control", 0, 1) == "attack"
    assert mentality_at_half_time("attack", 3, 1) == "defense"
    assert mentality_at_half_time("control", 1, 1) == "control"


def test_automatic_team_reacts_at_half_time():
    changed = 0
    for seed in range(100):
        result = simulate_match(
            make_team(), make_team(), random.Random(seed), "control", "control", away_automatic=True
        )
        first = [e for e in result.events if e.type == "attack" and e.second < HALF_SECONDS and e.outcome == "goal"]
        home, away = (sum(e.team == side for e in first) for side in ("home", "away"))
        expected = mentality_at_half_time("control", away, home)
        switches = [(e.team, e.second, e.style) for e in result.events if e.type == "mentality"]
        assert switches == ([("away", HALF_SECONDS, expected)] if expected != "control" else [])
        changed += bool(switches)
    assert changed > 20


def test_change_during_match_keeps_the_past():
    different = 0
    for seed in range(100):
        home, away = make_team(), make_team()
        args = ("control", "control")
        before = simulate_match(home, away, random.Random(seed), *args)
        after = simulate_match(home, away, random.Random(seed), *args, changes=[(70, "home", "attack")])
        switch = next(e for e in after.events if e.type == "mentality")
        assert 70 <= switch.second < 82
        assert [e for e in before.events if e.second < switch.second] == [
            e for e in after.events if e.second < switch.second
        ]
        different += before.events != [e for e in after.events if e.type != "mentality"]
    assert different > 90


def test_change_can_be_replayed_from_its_event():
    for seed in range(50):
        home, away = make_team(), make_team()
        first = simulate_match(home, away, random.Random(seed), "control", "control", changes=[(33.3, "away", "defense")])
        switch = next(e for e in first.events if e.type == "mentality")
        again = simulate_match(
            home, away, random.Random(seed), "control", "control", changes=[(switch.second, "away", "defense")]
        )
        assert again.events == first.events


def test_one_defender_stays_back_on_corner():
    checked = 0
    for result in run_many(make_team(), make_team(), n=300):
        lineups = {"home": result.home_lineup, "away": result.away_lineup}
        for event in result.events:
            if event.style == "corner":
                checked += 1
                resting = [p for i, p in enumerate(lineups[event.team]) if i not in (0, *event.path)]
                assert resting
    assert checked > 0


def test_rebound_gives_bigger_shot_chance():
    attacks = [e for r in run_many(make_team(), make_team(), n=2000) for e in r.events if e.type == "attack"]

    def shot_share(events):
        return sum(e.outcome in SHOTS for e in events) / len(events)

    rebounds = [e for e in attacks if e.style == "rebound"]
    others = [e for e in attacks if e.style != "rebound"]
    assert shot_share(rebounds) > 1.25 * shot_share(others)


def test_players_out_of_position_weaken_the_team():
    def team(places):
        natural = ("GK", "DF", "DF", "MF", "FW")
        return [LineupPlayer(FakePlayer(n, 14), place) for n, place in zip(natural, places)]

    regular = ("GK", "DF", "DF", "MF", "FW")
    mixed = ("GK", "DF", "FW", "MF", "DF")
    rng = random.Random(5)
    n = 800
    points = {"regular": 0, "mixed": 0}
    for i in range(n):
        names = ("regular", "mixed") if i % 2 == 0 else ("mixed", "regular")
        home, away = [team(regular if name == "regular" else mixed) for name in names]
        result = simulate_match(home, away, rng)
        difference = result.home_goals - result.away_goals
        points[names[0]] += 3 if difference > 0 else difference == 0
        points[names[1]] += 3 if difference < 0 else difference == 0
    assert points["regular"] / n > points["mixed"] / n + 0.4
