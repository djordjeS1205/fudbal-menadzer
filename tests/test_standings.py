from app.core.standings import compute_standings


RESULTS = [
    (1, 2, 3, 1),
    (2, 3, 2, 2),
    (3, 1, 0, 1),
]


def test_points_wins_and_goals():
    rows = {r.club_id: r for r in compute_standings([1, 2, 3], RESULTS)}

    assert (rows[1].played, rows[1].wins, rows[1].points) == (2, 2, 6)
    assert (rows[1].goals_for, rows[1].goals_against) == (4, 1)

    assert (rows[2].draws, rows[2].losses, rows[2].points) == (1, 1, 1)
    assert rows[2].goal_difference == -2

    assert (rows[3].draws, rows[3].losses, rows[3].points) == (1, 1, 1)
    assert rows[3].goal_difference == -1


def test_order_by_points_then_goal_difference():
    order = [r.club_id for r in compute_standings([1, 2, 3], RESULTS)]
    assert order == [1, 3, 2]


def test_order_by_goals_scored_when_points_and_difference_equal():
    results = [(1, 2, 2, 2), (3, 4, 0, 0)]
    order = [r.club_id for r in compute_standings([3, 4, 1, 2], results)]
    assert set(order[:2]) == {1, 2}


def test_club_without_matches_has_zero_row():
    rows = compute_standings([1], [])
    assert (rows[0].played, rows[0].points, rows[0].goal_difference) == (0, 0, 0)