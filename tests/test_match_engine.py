import random

from app.core.match_engine import simulate_match, HALF_SECONDS
from tests.factories import make_team


def run_many(home, away, n=2000, seed=1):
    rng = random.Random(seed)
    return [simulate_match(home, away, rng) for _ in range(n)]


def test_same_seed_gives_same_match():
    first = simulate_match(make_team(), make_team(), random.Random(42))
    second = simulate_match(make_team(), make_team(), random.Random(42))
    assert first == second


def test_goals_match_goal_events():
    for result in run_many(make_team(), make_team(), n=200):
        home_events = sum(e.type == "goal" and e.team == "home" for e in result.events)
        away_events = sum(e.type == "goal" and e.team == "away" for e in result.events)
        assert (result.home_goals, result.away_goals) == (home_events, away_events)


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