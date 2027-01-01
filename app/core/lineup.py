from dataclasses import dataclass
from typing import Optional

from app.core.fitness import rating_share


POSITION_ORDER = ["GK", "DF", "MF", "FW"]

FORMATIONS = {
    "2-1-1": {"DF": 2, "MF": 1, "FW": 1},
    "1-2-1": {"DF": 1, "MF": 2, "FW": 1},
    "1-1-2": {"DF": 1, "MF": 1, "FW": 2},
    "2-2": {"DF": 2, "MF": 0, "FW": 2},
    "3-1": {"DF": 3, "MF": 0, "FW": 1},
}

FIELD_LINES = {"DF": 0, "MF": 1, "FW": 2}
POSITION_PENALTIES = (0, 3, 5)
MIN_RATING = 1


@dataclass(eq=False)
class LineupPlayer:
    player: object
    position: str
    fitness: Optional[float] = None

    def __post_init__(self):
        if self.fitness is None:
            self.fitness = self.player.fitness

    @property
    def rating(self):
        return rating_at(self.player, self.position)

    @property
    def current_rating(self):
        return self.rating * rating_share(self.fitness)

    @property
    def shown_rating(self):
        return max(MIN_RATING, int(self.current_rating + 0.5))


def can_play(player, position):
    return (player.position == "GK") == (position == "GK")


def rating_at(player, position):
    if player.position == position:
        return player.rating
    distance = abs(FIELD_LINES[player.position] - FIELD_LINES[position])
    return max(MIN_RATING, player.rating - POSITION_PENALTIES[distance])


def current_rating_at(player, position):
    return rating_at(player, position) * rating_share(player.fitness)


def best_lineup(players, formation="2-1-1"):
    by_rating = sorted(players, key=lambda p: current_rating_at(p, p.position), reverse=True)
    lineup = [LineupPlayer(next(p for p in by_rating if p.position == "GK"), "GK")]
    missing = []

    for position, count in FORMATIONS[formation].items():
        chosen = [p for p in by_rating if p.position == position][:count]
        lineup += [LineupPlayer(p, position) for p in chosen]
        missing += [position] * (count - len(chosen))

    for position in missing:
        used = {entry.player for entry in lineup}
        free = [p for p in by_rating if p not in used and can_play(p, position)]
        if free:
            lineup.append(LineupPlayer(max(free, key=lambda p: current_rating_at(p, position)), position))

    return lineup


def validate_lineup(lineup, formation):
    if formation not in FORMATIONS:
        return "Nepoznata formacija."
    if len(lineup) != 5 or len({entry.player for entry in lineup}) != 5:
        return "Sastav mora imati tacno 5 razlicitih igraca."

    counts = {position: 0 for position in POSITION_ORDER}
    for entry in lineup:
        counts[entry.position] += 1

    if counts["GK"] != 1:
        return "Sastav mora imati tacno jednog golmana."
    if not all(can_play(entry.player, entry.position) for entry in lineup):
        return "Golman i igrac u polju ne mogu da zamene mesta."
    for position, needed in FORMATIONS[formation].items():
        if counts[position] != needed:
            return f"Formacija {formation} trazi {needed} {position}, a izabrano je {counts[position]}."
    return None
