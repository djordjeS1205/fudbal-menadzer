import random
from dataclasses import dataclass, field
from typing import Optional


HALF_SECONDS = 120
EXCLUSION_SECONDS = 15
DURATIONS = {"kept": 2.6, "lost": 2.6, "saved": 3.2, "missed": 3.2, "blocked": 3.2, "goal": 5.0, "foul": 5.5}
DURATION_SPREAD = 0.4
KICKOFF_TIME = 1.0
MIN_ACTION = 2.0
FOUL_CHANCE = 0.014
EXCLUSION_PENALTY = 0.75
HOME_ADVANTAGE = 1.05
BASE_CHANCE = 0.62
BASE_GOAL = 0.56
SAVE_SHARE = 0.55
BLOCK_SHARE = 0.2
REBOUND_BOOST = 1.5
BLOCK_BALL_TO = {"out": 0.35, "rival": 0.30, "mate": 0.35}
SAVE_BALL_TO = {"keeper": 0.50, "mate": 0.20, "rival": 0.15, "out": 0.15}
WING_SHARE = 0.5
LOSS_FACTOR = 0.42
MF_LONG_SHARE = 0.4

ATTACK_WEIGHTS = {"FW": 1.0, "MF": 0.5, "DF": 0.3}
DEFENSE_WEIGHTS = {"DF": 1.0, "MF": 0.5, "FW": 0.3}
MIDFIELD_WEIGHTS = {"MF": 0.7, "DF": 0.6, "FW": 0.6}
SHOOTER_WEIGHTS = {"FW": 3, "MF": 2, "DF": 1}
COUNTER_SHOOTER_WEIGHTS = {"FW": 4, "MF": 2, "DF": 0.5}
PASS_WEIGHTS = {
    "build": {"DF": 1.0, "MF": 1.5, "FW": 2.0},
    "counter": {"DF": 0.5, "MF": 1.5, "FW": 3.0},
    "rebound": {"DF": 0.5, "MF": 1.5, "FW": 3.0},
}
PASS_COUNTS = {"build": (1, 2), "counter": (1, 2), "rebound": (1, 1)}
RESTART_PASSES = (2, 3)
MARKER_OF = {"FW": "DF", "MF": "MF", "DF": "FW"}
MARKER_WEIGHT = 20

@dataclass
class MatchEvent:
    second: float
    team: str
    type: str
    path: Optional[tuple] = None
    slot: Optional[int] = None
    outcome: Optional[str] = None
    style: Optional[str] = None
    ball_to: Optional[str] = None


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
        self.excluded_slot = None

    def _strength(self, weights):
        return sum(p.rating * weights[p.position] for p in self.field_players)

    def factor(self, second):
        return EXCLUSION_PENALTY if second < self.excluded_until else 1.0

    def slot_of(self, player):
        return next(i for i, p in enumerate(self.slots) if p is player)

    def available(self, second):
        if second < self.excluded_until:
            return [p for p in self.field_players if self.slot_of(p) != self.excluded_slot]
        return self.field_players


def _build_up(team, details, second, style, first=None, counts=None):
    weights = PASS_WEIGHTS[style]
    low, high = counts or PASS_COUNTS[style]
    available = team.available(second)
    count = details.randint(low, high)
    passes = []
    previous = first if any(p is first for p in available) else None
    if previous is not None:
        passes.append(team.slot_of(previous))
    while len(passes) < count:
        options = [p for p in available if p is not previous]
        previous = details.choices(options, weights=[weights[p.position] for p in options])[0]
        passes.append(team.slot_of(previous))
    return passes


def _marker_of(defender, victim, details, second):
    candidates = defender.available(second)
    marker = MARKER_OF[victim.position]
    weights = [MARKER_WEIGHT if p.position == marker else 1 for p in candidates]
    return details.choices(candidates, weights=weights)[0]


def _pick(rng, shares):
    return rng.choices(list(shares), weights=list(shares.values()))[0]


def _collector(team, details, second, weights):
    candidates = team.available(second)
    return details.choices(candidates, weights=[weights[p.position] for p in candidates])[0]


def _after_shot(attacker, defender, outcome, ball_to, details, second):
    if ball_to == "rival":
        return attacker, _collector(attacker, details, second, SHOOTER_WEIGHTS), "rebound"
    if ball_to == "out":
        return attacker, None, "build"
    if ball_to == "mate":
        style = "counter" if outcome == "blocked" else "build"
        return defender, _collector(defender, details, second, DEFENSE_WEIGHTS), style
    return defender, None, "build"


def _duration(outcome, details, second, end, kickoff=False):
    duration = DURATIONS[outcome] + details.uniform(-DURATION_SPREAD, DURATION_SPREAD)
    if kickoff:
        duration += KICKOFF_TIME
    return round(min(duration, end - second), 1)


def simulate_match(home_players, away_players, rng=None):
    rng = rng or random.Random()
    home = TeamInMatch(home_players, "home")
    away = TeamInMatch(away_players, "away")
    details = random.Random(rng.getrandbits(32))
    result = MatchResult(home_lineup=list(home.slots), away_lineup=list(away.slots))

    def other(team):
        return away if team is home else home

    for half_start in (0, HALF_SECONDS):
        end = half_start + HALF_SECONDS
        second = half_start
        home_mid = home.midfield * HOME_ADVANTAGE * home.factor(second)
        away_mid = away.midfield * away.factor(second)
        owner = home if rng.random() < home_mid / (home_mid + away_mid) else away
        first_holder = None
        style = "build"
        kickoff = True

        while end - second >= MIN_ACTION:
            attacker, defender = owner, other(owner)
            passes = _build_up(attacker, details, second, style, first_holder)

            can_foul = (
                not kickoff
                and second >= defender.excluded_until
                and second + DURATIONS["foul"] + DURATION_SPREAD + MIN_ACTION <= end
            )
            if can_foul and rng.random() < FOUL_CHANCE:
                victim = attacker.slots[passes[-1]]
                fouler_slot = defender.slot_of(_marker_of(defender, victim, details, second))
                restart = _build_up(attacker, details, second, "build", victim, RESTART_PASSES)
                result.events.append(MatchEvent(
                    second, attacker.side, "attack",
                    path=tuple(passes), slot=fouler_slot, outcome="foul", style=style,
                ))
                result.events.append(MatchEvent(second, attacker.side, "free_kick", path=tuple(restart)))
                start = round(second + _duration("foul", details, second, end), 1)
                defender.excluded_until = start + EXCLUSION_SECONDS
                defender.excluded_slot = fouler_slot
                result.events.append(MatchEvent(start, defender.side, "exclusion", slot=fouler_slot))
                first_holder = attacker.slots[restart[-1]]
                style = "build"
                second = start
                continue

            attack = attacker.attack * attacker.factor(second)
            defense = defender.defense * defender.factor(second)

            chance = BASE_CHANCE * attack / (attack + defense)
            if style == "rebound":
                chance *= REBOUND_BOOST

            if rng.random() >= chance:
                keep_mid = attacker.midfield * attacker.factor(second)
                press_mid = defender.midfield * defender.factor(second)
                if attacker is home:
                    keep_mid *= HOME_ADVANTAGE
                else:
                    press_mid *= HOME_ADVANTAGE

                if rng.random() >= LOSS_FACTOR * press_mid / (keep_mid + press_mid):
                    result.events.append(MatchEvent(
                        second, attacker.side, "attack",
                        path=tuple(passes), slot=passes[-1], outcome="kept", style=style,
                    ))
                    first_holder = attacker.slots[passes[-1]]
                    style = "build"
                    second = round(second + _duration("kept", details, second, end, kickoff), 1)
                    kickoff = False
                    continue

                interceptor = _marker_of(defender, attacker.slots[passes[-1]], details, second)
                result.events.append(MatchEvent(
                    second, attacker.side, "attack",
                    path=tuple(passes), slot=defender.slot_of(interceptor), outcome="lost", style=style,
                ))
                owner, first_holder, style = defender, interceptor, "counter"
                second = round(second + _duration("lost", details, second, end, kickoff), 1)
                kickoff = False
                continue

            candidates = attacker.available(second)
            shooter_weights = COUNTER_SHOOTER_WEIGHTS if style == "counter" else SHOOTER_WEIGHTS
            shooter = rng.choices(candidates, weights=[shooter_weights[p.position] for p in candidates])[0]
            shooter_slot = attacker.slot_of(shooter)
            keeper = defender.goalkeeper.rating
            blocked = rng.random() < BLOCK_SHARE
            goal = not blocked and rng.random() < BASE_GOAL * shooter.rating / (shooter.rating + keeper)

            ball_to = None
            if blocked:
                outcome = "blocked"
                ball_to = _pick(rng, BLOCK_BALL_TO)
            elif goal:
                outcome = "goal"
            elif rng.random() < SAVE_SHARE:
                outcome = "saved"
                ball_to = _pick(rng, SAVE_BALL_TO)
            else:
                outcome = "missed"

            shot_style = style
            if style == "build":
                if shooter.position == "DF" or (shooter.position == "MF" and details.random() < MF_LONG_SHARE):
                    shot_style = "long"
                elif details.random() < WING_SHARE:
                    shot_style = "wing"

            if passes[-1] != shooter_slot:
                passes.append(shooter_slot)
            path = tuple(passes)

            result.events.append(MatchEvent(
                second, attacker.side, "attack",
                path=path, slot=shooter_slot, outcome=outcome, style=shot_style, ball_to=ball_to,
            ))
            if goal:
                if attacker is home:
                    result.home_goals += 1
                else:
                    result.away_goals += 1

            owner, first_holder, style = _after_shot(attacker, defender, outcome, ball_to, details, second)
            second = round(second + _duration(outcome, details, second, end, kickoff), 1)
            kickoff = goal

    return result