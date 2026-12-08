import random
from dataclasses import dataclass, field
from typing import Optional


HALF_SECONDS = 120
TICK_SECONDS = 5
EXCLUSION_SECONDS = 15
EXCLUSION_CHANCE = 0.01
EXCLUSION_PENALTY = 0.75
HOME_ADVANTAGE = 1.05
BASE_CHANCE = 0.7
BASE_GOAL = 0.66
SAVE_SHARE = 0.55

ATTACK_WEIGHTS = {"FW": 1.0, "MF": 0.5, "DF": 0.3}
DEFENSE_WEIGHTS = {"DF": 1.0, "MF": 0.5, "FW": 0.3}
MIDFIELD_WEIGHTS = {"MF": 0.7, "DF": 0.6, "FW": 0.6}
SHOOTER_WEIGHTS = {"FW": 3, "MF": 2, "DF": 1}


@dataclass
class MatchEvent:
    second: int
    team: str
    type: str
    path: Optional[tuple] = None
    slot: Optional[int] = None
    outcome: Optional[str] = None


@dataclass
class MatchResult:
    home_goals: int = 0
    away_goals: int = 0
    events: list[MatchEvent] = field(default_factory=list)
    home_lineup: list = field(default_factory=list)
    away_lineup: list = field(default_factory=list)


class TeamInMatch:
    def __init__(self, players, side):
        self.side = side
        self.goalkeeper = next(p for p in players if p.position == "GK")
        self.field_players = [p for p in players if p is not self.goalkeeper]
        self.slots = [self.goalkeeper] + self.field_players
        self.attack = self._strength(ATTACK_WEIGHTS)
        self.defense = self._strength(DEFENSE_WEIGHTS)
        self.midfield = self._strength(MIDFIELD_WEIGHTS)
        self.excluded_until = -1

    def _strength(self, weights):
        return sum(p.rating * weights[p.position] for p in self.field_players)

    def factor(self, second):
        return EXCLUSION_PENALTY if second < self.excluded_until else 1.0

    def slot_of(self, player):
        return next(i for i, p in enumerate(self.slots) if p is player)


def _build_up(team, details):
    passes = []
    previous = None
    for _ in range(details.randint(1, 3)):
        options = [p for p in team.field_players if p is not previous]
        previous = details.choice(options)
        passes.append(team.slot_of(previous))
    return passes


def simulate_match(home_players, away_players, rng=None):
    rng = rng or random.Random()
    home = TeamInMatch(home_players, "home")
    away = TeamInMatch(away_players, "away")
    details = random.Random(rng.getrandbits(32))
    result = MatchResult(home_lineup=list(home.slots), away_lineup=list(away.slots))

    for second in range(0, 2 * HALF_SECONDS, TICK_SECONDS):
        for team in (home, away):
            if second >= team.excluded_until and rng.random() < EXCLUSION_CHANCE:
                team.excluded_until = second + EXCLUSION_SECONDS
                result.events.append(MatchEvent(second, team.side, "exclusion"))

        home_mid = home.midfield * HOME_ADVANTAGE * home.factor(second)
        away_mid = away.midfield * away.factor(second)
        if rng.random() < home_mid / (home_mid + away_mid):
            attacker, defender = home, away
        else:
            attacker, defender = away, home

        passes = _build_up(attacker, details)

        attack = attacker.attack * attacker.factor(second)
        defense = defender.defense * defender.factor(second)
        if rng.random() >= BASE_CHANCE * attack / (attack + defense):
            weights = [DEFENSE_WEIGHTS[p.position] for p in defender.field_players]
            interceptor = details.choices(defender.field_players, weights=weights)[0]
            result.events.append(MatchEvent(
                second, attacker.side, "attack",
                path=tuple(passes), slot=defender.slot_of(interceptor), outcome="lost",
            ))
            continue

        weights = [SHOOTER_WEIGHTS[p.position] for p in attacker.field_players]
        shooter = rng.choices(attacker.field_players, weights=weights)[0]
        shooter_slot = attacker.slot_of(shooter)
        keeper = defender.goalkeeper.rating
        goal = rng.random() < BASE_GOAL * shooter.rating / (shooter.rating + keeper)

        if goal:
            outcome = "goal"
        elif details.random() < SAVE_SHARE:
            outcome = "saved"
        else:
            outcome = "missed"

        if passes[-1] == shooter_slot:
            passes = passes[:-1]
        path = tuple(passes + [shooter_slot])

        result.events.append(MatchEvent(
            second, attacker.side, "attack", path=path, slot=shooter_slot, outcome=outcome,
        ))
        result.events.append(MatchEvent(second, attacker.side, "chance"))
        if goal:
            result.events.append(MatchEvent(second, attacker.side, "goal"))
            if attacker is home:
                result.home_goals += 1
            else:
                result.away_goals += 1

    return result