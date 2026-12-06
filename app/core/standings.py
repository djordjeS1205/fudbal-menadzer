from dataclasses import dataclass


@dataclass
class StandingRow:
    club_id: int
    played: int = 0
    wins: int = 0
    draws: int = 0
    losses: int = 0
    goals_for: int = 0
    goals_against: int = 0

    @property
    def goal_difference(self):
        return self.goals_for - self.goals_against

    @property
    def points(self):
        return 3 * self.wins + self.draws


def _record(row, scored, conceded):
    row.played += 1
    row.goals_for += scored
    row.goals_against += conceded
    if scored > conceded:
        row.wins += 1
    elif scored == conceded:
        row.draws += 1
    else:
        row.losses += 1


def compute_standings(club_ids, results):
    rows = {club_id: StandingRow(club_id) for club_id in club_ids}
    for home_id, away_id, home_goals, away_goals in results:
        _record(rows[home_id], home_goals, away_goals)
        _record(rows[away_id], away_goals, home_goals)
    return sorted(
        rows.values(),
        key=lambda r: (r.points, r.goal_difference, r.goals_for),
        reverse=True,
    )