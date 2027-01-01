from dataclasses import dataclass


@dataclass(frozen=True)
class Mentality:
    shot: float = 1.0
    allow: float = 1.0
    keep: float = 1.0
    counter: float = 1.0
    tempo: float = 1.0
    foul: float = 1.0
    effort: float = 1.0


NEUTRAL = Mentality()
MENTALITIES = {
    "attack": Mentality(shot=1.20, allow=1.12, keep=0.95, counter=1.05, tempo=0.95, foul=1.0, effort=1.15),
    "control": Mentality(shot=0.95, allow=0.98, keep=1.15, counter=0.95, tempo=1.05, foul=0.8),
    "defense": Mentality(shot=0.82, allow=0.82, keep=1.00, counter=0.90, tempo=1.0, foul=1.2, effort=0.9),
}
DEFAULT_MENTALITY = "control"
STRENGTH_GAP = 1.0
SAFE_LEAD = 2


def mentality_before_match(own_rating, rival_rating):
    gap = own_rating - rival_rating
    if gap >= STRENGTH_GAP:
        return "attack"
    if gap <= -STRENGTH_GAP:
        return "defense"
    return "control"


def mentality_at_half_time(current, goals_for, goals_against):
    if goals_for < goals_against:
        return "attack"
    if goals_for - goals_against >= SAFE_LEAD:
        return "defense"
    return current
