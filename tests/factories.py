from dataclasses import dataclass


@dataclass(eq=False)
class FakePlayer:
    position: str
    rating: int
    fitness: float = 100


def make_team(formation=(2, 1, 1), rating=12, gk_rating=None):
    defenders, midfielders, forwards = formation
    players = [FakePlayer("GK", gk_rating or rating)]
    players += [FakePlayer("DF", rating) for _ in range(defenders)]
    players += [FakePlayer("MF", rating) for _ in range(midfielders)]
    players += [FakePlayer("FW", rating) for _ in range(forwards)]
    return players


def make_squad():
    ratings = {
        "GK": [14, 9],
        "DF": [15, 13, 11, 8],
        "MF": [16, 12, 7],
        "FW": [18, 10, 6],
    }
    return [FakePlayer(position, r) for position, values in ratings.items() for r in values]