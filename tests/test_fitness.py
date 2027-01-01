import random

import pytest

from app.core.fitness import recover
from app.core.lineup import LineupPlayer, best_lineup
from app.core.match_engine import simulate_match
from app.core.squads import CLUBS, SQUADS
from tests.factories import FakePlayer, make_team


def test_rating_includes_place_and_fitness():
    entry = LineupPlayer(FakePlayer("DF", 15, 60), "FW")
    assert entry.rating == 10
    assert entry.current_rating == pytest.approx(8.8)
    assert entry.shown_rating == 9


def test_recovery_between_rounds():
    assert recover(70, 1) == 90
    assert recover(40, 0) == 75
    assert recover(95, 0) == 100


def test_match_cost_by_position_and_mentality():
    neutral = simulate_match(make_team(), make_team(), random.Random(1))
    assert neutral.home_fitness == pytest.approx([90, 70, 70, 65.5, 70])
    result = simulate_match(make_team(), make_team(), random.Random(1), "attack", "defense")
    assert result.home_fitness == pytest.approx([88.5, 65.5, 65.5, 60.325, 65.5])
    assert result.away_fitness == pytest.approx([91, 73, 73, 68.95, 73])


def test_fitness_never_drops_below_zero():
    team = make_team()
    for player in team:
        player.fitness = 5
    assert min(simulate_match(team, make_team(), random.Random(1)).home_fitness) == 0


def test_mentality_change_costs_only_from_that_moment():
    result = simulate_match(
        make_team(), make_team(), random.Random(3), "control", "control", changes=[(120, "home", "attack")]
    )
    assert result.home_fitness[1] == pytest.approx(70 - 15 * 0.15, abs=0.1)


def test_tired_team_scores_fewer_points():
    rng = random.Random(4)
    points = {"fresh": 0, "tired": 0}
    for i in range(800):
        fresh, tired = make_team(), make_team()
        for player in tired:
            player.fitness = 30
        names = ("fresh", "tired") if i % 2 == 0 else ("tired", "fresh")
        teams = {"fresh": fresh, "tired": tired}
        result = simulate_match(teams[names[0]], teams[names[1]], rng)
        difference = result.home_goals - result.away_goals
        points[names[0]] += 3 if difference > 0 else difference == 0
        points[names[1]] += 3 if difference < 0 else difference == 0
    assert points["fresh"] > points["tired"] * 1.2


def test_automatic_lineup_rests_tired_players():
    squad = [FakePlayer(p, r) for p, r in (("GK", 14), ("DF", 15), ("DF", 14), ("DF", 13), ("MF", 14), ("FW", 14))]
    squad[1].fitness = 40
    chosen = [entry.player for entry in best_lineup(squad)]
    assert squad[1] not in chosen and squad[3] in chosen


def test_all_squads_have_the_same_shape_and_total_rating():
    assert set(SQUADS) == {short_name for _, short_name, _ in CLUBS}
    for squad in SQUADS.values():
        assert [len(squad[p]) for p in ("GK", "DF", "MF", "FW")] == [2, 4, 3, 3]
        assert sum(rating for players in squad.values() for _, _, rating in players) == 180


def test_icons_and_best_players_are_spread_evenly():
    names = [(first, last) for squad in SQUADS.values() for players in squad.values() for first, last, _ in players]
    assert len(set(names)) == len(names)
    for squad in SQUADS.values():
        ratings = [rating for players in squad.values() for _, _, rating in players]
        assert sum(rating >= 18 for rating in ratings) == 2
        assert sum(rating in (16, 17) for rating in ratings) in (2, 3)
