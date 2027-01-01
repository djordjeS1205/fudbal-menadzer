import pytest

from app.core.lineup import FORMATIONS, LineupPlayer, best_lineup, rating_at, validate_lineup
from tests.factories import FakePlayer, make_squad


def pick(squad, position, count):
    return [LineupPlayer(p, position) for p in squad if p.position == position][:count]


@pytest.mark.parametrize("formation", FORMATIONS)
def test_best_lineup_is_valid_for_every_formation(formation):
    lineup = best_lineup(make_squad(), formation)
    assert validate_lineup(lineup, formation) is None


def test_best_lineup_picks_highest_ratings():
    lineup = best_lineup(make_squad(), "2-1-1")
    ratings = sorted((p.position, p.rating) for p in lineup)
    assert ratings == [("DF", 13), ("DF", 15), ("FW", 18), ("GK", 14), ("MF", 16)]


def test_best_lineup_fills_missing_position_with_best_field_player():
    squad = [FakePlayer("GK", 10)] + [FakePlayer("DF", r) for r in (15, 14, 13, 12)]
    lineup = best_lineup(squad, "2-1-1")
    assert len(lineup) == 5
    assert sum(p.position == "GK" for p in lineup) == 1
    assert validate_lineup(lineup, "2-1-1") is None
    assert sorted((p.position, p.rating) for p in lineup) == [
        ("DF", 14), ("DF", 15), ("FW", 7), ("GK", 10), ("MF", 10)
    ]


def test_valid_lineup():
    squad = make_squad()
    lineup = pick(squad, "GK", 1) + pick(squad, "DF", 2) + pick(squad, "MF", 1) + pick(squad, "FW", 1)
    assert validate_lineup(lineup, "2-1-1") is None


def test_two_goalkeepers_rejected():
    squad = make_squad()
    lineup = pick(squad, "GK", 2) + pick(squad, "DF", 2) + pick(squad, "FW", 1)
    assert "golmana" in validate_lineup(lineup, "2-1-1")


def test_wrong_formation_rejected():
    squad = make_squad()
    lineup = pick(squad, "GK", 1) + pick(squad, "DF", 2) + pick(squad, "FW", 2)
    assert "3-1" in validate_lineup(lineup, "3-1")


def test_same_player_twice_rejected():
    squad = make_squad()
    goalkeeper = pick(squad, "GK", 1)
    defender = pick(squad, "DF", 1)
    lineup = goalkeeper + defender + defender + pick(squad, "MF", 1) + pick(squad, "FW", 1)
    assert "razlicitih" in validate_lineup(lineup, "2-1-1")


def test_four_players_rejected():
    squad = make_squad()
    lineup = pick(squad, "GK", 1) + pick(squad, "DF", 2) + pick(squad, "FW", 1)
    assert "razlicitih" in validate_lineup(lineup, "2-1-1")


def test_unknown_formation_rejected():
    assert validate_lineup([], "4-0") == "Nepoznata formacija."


@pytest.mark.parametrize("natural, place, expected", [
    ("DF", "DF", 15),
    ("DF", "MF", 12),
    ("MF", "DF", 12),
    ("MF", "FW", 12),
    ("FW", "MF", 12),
    ("DF", "FW", 10),
    ("FW", "DF", 10),
])
def test_rating_drops_with_distance_from_own_position(natural, place, expected):
    assert rating_at(FakePlayer(natural, 15), place) == expected


def test_rating_never_drops_below_one():
    assert rating_at(FakePlayer("DF", 3), "FW") == 1


def test_field_player_cannot_be_goalkeeper():
    squad = make_squad()
    lineup = pick(squad, "GK", 1) + pick(squad, "DF", 2) + pick(squad, "MF", 1) + pick(squad, "FW", 1)
    lineup[0].position, lineup[1].position = "DF", "GK"
    assert "Golman" in validate_lineup(lineup, "2-1-1")
