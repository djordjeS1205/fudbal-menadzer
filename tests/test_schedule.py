import pytest

from app.core.schedule import round_robin


@pytest.mark.parametrize("num_clubs", [4, 6, 10])
def test_number_of_rounds_and_matches(num_clubs):
    rounds = round_robin(range(num_clubs))
    assert len(rounds) == 2 * (num_clubs - 1)
    assert all(len(r) == num_clubs // 2 for r in rounds)


def test_each_pair_plays_once_at_home_and_once_away():
    matches = [m for r in round_robin(range(10)) for m in r]
    assert len(matches) == 90
    assert len(set(matches)) == 90


def test_no_club_plays_twice_in_same_round():
    for r in round_robin(range(10)):
        clubs = [club for match in r for club in match]
        assert len(clubs) == len(set(clubs))


def test_odd_number_of_clubs_gets_a_bye():
    rounds = round_robin(range(5))
    matches = [m for r in rounds for m in r]
    assert len(rounds) == 10
    assert len(set(matches)) == 20
    assert all(None not in match for match in matches)