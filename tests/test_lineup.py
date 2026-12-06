import pytest

from app.core.lineup import FORMATIONS, best_lineup, validate_lineup
from tests.factories import FakePlayer, make_squad


def pick(squad, position, count):
    return [p for p in squad if p.position == position][:count]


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
    assert validate_lineup(make_squad()[:5], "4-0") == "Nepoznata formacija."
    