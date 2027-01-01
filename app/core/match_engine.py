import random
from dataclasses import dataclass, field
from typing import Optional

from app.core.fitness import FULL_FITNESS, fitness_cost, rating_share
from app.core.mentality import MENTALITIES, NEUTRAL, mentality_at_half_time


HALF_SECONDS = 120
EXCLUSION_SECONDS = 15
DURATIONS = {"kept": 2.6, "lost": 2.6, "saved": 3.2, "missed": 3.2, "blocked": 3.2, "goal": 5.0, "foul": 5.5, "penalty": 4.4}
DURATION_SPREAD = 0.4
RESTART_TIMES = {None: 0.0, "kickoff": 1.0, "kick_in": 1.8, "corner": 2.5, "penalty": 2.5}
MIN_ACTIONS = {None: 2.0, "kickoff": 2.5, "kick_in": 3.0, "corner": 4.0, "penalty": 4.5}
FOUL_CHANCE = 0.014
EXCLUSION_PENALTY = 0.75
HOME_ADVANTAGE = 1.05
BASE_CHANCE = 0.63
BASE_GOAL = 0.51
SAVE_SHARE = 0.55
BLOCK_SHARE = 0.2
REBOUND_BOOST = 1.5
BLOCK_BALL_TO = {"out": 0.35, "rival": 0.30, "mate": 0.35}
SAVE_BALL_TO = {"keeper": 0.50, "mate": 0.20, "rival": 0.15, "out": 0.15}
CORNER_SHARE = {"blocked": 0.6, "saved": 0.85}
KEPT_OUT_SHARE = 0.06
CORNER_SHOT = 1.0
CORNER_GOAL = 0.72
CORNER_NO_SHOT = {"cleared": 0.55, "keeper": 0.18, "short": 0.27}
CORNER_COUNTER_SHARE = 0.5
BREAKAWAY_SHARE = {"counter": 0.16, "build": 0.035}
BREAKAWAY_GOAL = 1.15
BREAKAWAY_GOAL_MAX = 0.85
BREAKAWAY_TIME = 0.8
BREAKAWAY_MIN = 4.0
PENALTY_SHARE = {"counter": 0.04, "breakaway": 0.10, "wing": 0.03}
PENALTY_GOAL = 1.5
PENALTY_GOAL_MAX = 0.9
PENALTY_EXCLUSION = 0.6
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
KICK_IN_PASSES = (2, 2)
TAKER_WEIGHTS = {"DF": 1, "MF": 3, "FW": 1}
SAFETY_ORDER = {"DF": 0, "MF": 1, "FW": 2}
MARKER_OF = {"FW": "DF", "MF": "MF", "DF": "FW"}
MARKER_WEIGHT = 20
SUBSTITUTION_RESTARTS = ("kickoff", "kick_in", "corner")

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
class Substitution:
    second: float
    team: str
    slot: int
    source: object
    fitness: float = FULL_FITNESS


@dataclass
class MatchResult:
    home_goals: int = 0
    away_goals: int = 0
    events: list[MatchEvent] = field(default_factory=list)
    home_lineup: list = field(default_factory=list)
    away_lineup: list = field(default_factory=list)
    home_fitness: list = field(default_factory=list)
    away_fitness: list = field(default_factory=list)
    substitutions: list[Substitution] = field(default_factory=list)


class MatchPlayer:
    def __init__(self, source):
        self.source = source
        self.position = source.position
        self.full_rating = source.rating
        self.attack_weight = ATTACK_WEIGHTS.get(source.position, 0)
        self.defense_weight = DEFENSE_WEIGHTS.get(source.position, 0)
        self.midfield_weight = MIDFIELD_WEIGHTS.get(source.position, 0)
        self.second_cost = fitness_cost(source.position, 1)
        self.fitness = getattr(source, "fitness", FULL_FITNESS)
        self.rating = self.full_rating * rating_share(self.fitness)

    def tire(self, effort):
        self.fitness = max(0.0, self.fitness - self.second_cost * effort)
        self.rating = self.full_rating * rating_share(self.fitness)


class TeamInMatch:
    def __init__(self, players, side, mentality=None, automatic=False):
        self.side = side
        self.automatic = automatic
        self.set_mentality(mentality)
        players = [MatchPlayer(p) for p in players]
        self.goalkeeper = next(p for p in players if p.position == "GK")
        self.field_players = [p for p in players if p is not self.goalkeeper]
        self.slots = [self.goalkeeper] + self.field_players
        self.starters = list(self.slots)
        self.clock = 0
        self._update_strength()
        self.excluded_until = -1
        self.excluded_slot = None

    def set_mentality(self, name):
        self.mentality_name = name
        self.mentality = MENTALITIES[name] if name else NEUTRAL

    def _update_strength(self):
        attack = defense = midfield = 0
        for player in self.field_players:
            attack += player.rating * player.attack_weight
            defense += player.rating * player.defense_weight
            midfield += player.rating * player.midfield_weight
        self.attack, self.defense, self.midfield = attack, defense, midfield

    def play_until(self, second):
        if second == self.clock:
            return
        effort = (second - self.clock) * self.mentality.effort
        self.clock = second
        for player in self.slots:
            player.tire(effort)
        self._update_strength()

    def is_excluded(self, slot, second):
        return second < self.excluded_until and slot == self.excluded_slot

    def substitute(self, slot, source):
        player = MatchPlayer(source)
        self.slots[slot] = player
        self.goalkeeper, *self.field_players = self.slots
        self._update_strength()
        return player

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
    if ball_to in ("corner", "kick_in"):
        return attacker, _collector(attacker, details, second, TAKER_WEIGHTS), "build"
    if ball_to == "mate":
        style = "counter" if outcome == "blocked" else "build"
        return defender, _collector(defender, details, second, DEFENSE_WEIGHTS), style
    return defender, None, "build"


def _ball_after(rng, outcome, shares):
    ball_to = _pick(rng, shares)
    if ball_to == "out":
        return "corner" if rng.random() < CORNER_SHARE[outcome] else "kick_in"
    return ball_to


def _shot_result(shooter, keeper, base_goal, rng):
    if rng.random() < BLOCK_SHARE:
        return "blocked", _ball_after(rng, "blocked", BLOCK_BALL_TO)
    if rng.random() < base_goal * shooter.rating / (shooter.rating + keeper.rating):
        return "goal", None
    if rng.random() < SAVE_SHARE:
        return "saved", _ball_after(rng, "saved", SAVE_BALL_TO)
    return "missed", None


def _one_on_one_result(shooter, keeper, base_goal, limit, rng):
    chance = min(base_goal * shooter.rating / (shooter.rating + keeper.rating), limit)
    if rng.random() < chance:
        return "goal", None
    if rng.random() < SAVE_SHARE:
        return "saved", _ball_after(rng, "saved", SAVE_BALL_TO)
    return "missed", None


def _penalty_taker(team, second):
    return max(team.available(second), key=lambda p: (p.rating, SHOOTER_WEIGHTS[p.position]))


def _play_corner(attacker, defender, taker, second, rng, details):
    available = attacker.available(second)
    if not any(p is taker for p in available):
        taker = _collector(attacker, details, second, TAKER_WEIGHTS)
    others = [p for p in available if p is not taker]
    safety = min(others, key=lambda p: SAFETY_ORDER[p.position])
    targets = [p for p in others if p is not safety]
    target = rng.choices(targets, weights=[SHOOTER_WEIGHTS[p.position] for p in targets])[0]
    target_slot = attacker.slot_of(target)
    path = (attacker.slot_of(taker), target_slot)

    attack = attacker.attack * attacker.factor(second)
    defense = defender.defense * defender.factor(second)
    if rng.random() < CORNER_SHOT * attack / (attack + defense):
        outcome, ball_to = _shot_result(target, defender.goalkeeper, CORNER_GOAL, rng)
        return path, target_slot, outcome, ball_to, _after_shot(attacker, defender, outcome, ball_to, details, second)

    result = _pick(rng, CORNER_NO_SHOT)
    if result == "short":
        return path, target_slot, "kept", None, (attacker, target, "build")
    if result == "keeper":
        return path, 0, "lost", "keeper", (defender, None, "build")
    clearer = _marker_of(defender, target, details, second)
    style = "counter" if rng.random() < CORNER_COUNTER_SHARE else "build"
    return path, defender.slot_of(clearer), "lost", None, (defender, clearer, style)


def _restart_of(outcome, ball_to):
    if outcome == "goal":
        return "kickoff"
    return ball_to if ball_to in ("corner", "kick_in") else None


def _duration(outcome, details, second, end, restart=None, extra=0.0):
    duration = DURATIONS[outcome] + details.uniform(-DURATION_SPREAD, DURATION_SPREAD) + RESTART_TIMES[restart] + extra
    return round(min(duration, end - second), 1)


def simulate_match(
    home_players, away_players, rng=None,
    home_mentality=None, away_mentality=None, home_automatic=False, away_automatic=False,
    changes=(), substitutions=(),
):
    rng = rng or random.Random()
    home = TeamInMatch(home_players, "home", home_mentality, home_automatic)
    away = TeamInMatch(away_players, "away", away_mentality, away_automatic)
    details = random.Random(rng.getrandbits(32))
    result = MatchResult(
        home_lineup=[p.source for p in home.slots], away_lineup=[p.source for p in away.slots],
    )

    pending = sorted(changes, key=lambda change: change[0])
    requested = sorted(substitutions, key=lambda substitution: substitution[0])
    entered = []

    def other(team):
        return away if team is home else home

    def switch(team, name, second):
        if name != team.mentality_name:
            team.set_mentality(name)
            result.events.append(MatchEvent(second, team.side, "mentality", style=name))

    def apply_changes(second):
        while pending and pending[0][0] <= second:
            _, side, name = pending.pop(0)
            switch(home if side == "home" else away, name, second)

    def apply_substitutions(second):
        waiting = []
        for request in requested:
            moment, side, slot, source = request
            team = home if side == "home" else away
            if moment > second or team.is_excluded(slot, second):
                waiting.append(request)
                continue
            substitution = Substitution(second, side, slot, source)
            entered.append((substitution, team.substitute(slot, source)))
        requested[:] = waiting

    for half_start in (0, HALF_SECONDS):
        end = half_start + HALF_SECONDS
        second = half_start
        home.play_until(second)
        away.play_until(second)
        if half_start == HALF_SECONDS:
            for team, scored, conceded in (
                (home, result.home_goals, result.away_goals),
                (away, result.away_goals, result.home_goals),
            ):
                if team.automatic:
                    switch(team, mentality_at_half_time(team.mentality_name, scored, conceded), second)
        home_mid = home.midfield * HOME_ADVANTAGE * home.factor(second)
        away_mid = away.midfield * away.factor(second)
        owner = home if rng.random() < home_mid / (home_mid + away_mid) else away
        first_holder = None
        style = "build"
        restart = "kickoff"
        ball_out = False

        while end - second >= MIN_ACTIONS[restart]:
            home.play_until(second)
            away.play_until(second)
            apply_changes(second)
            if ball_out or restart in SUBSTITUTION_RESTARTS:
                apply_substitutions(second)
            ball_out = False
            attacker, defender = owner, other(owner)

            if restart == "corner":
                path, slot, outcome, ball_to, following = _play_corner(
                    attacker, defender, first_holder, second, rng, details
                )
                result.events.append(MatchEvent(
                    second, attacker.side, "attack",
                    path=path, slot=slot, outcome=outcome, style="corner", ball_to=ball_to,
                ))
                if outcome == "goal":
                    if attacker is home:
                        result.home_goals += 1
                    else:
                        result.away_goals += 1
                owner, first_holder, style = following
                second = round(second + _duration(outcome, details, second, end, restart), 1)
                restart = _restart_of(outcome, ball_to)
                ball_out = outcome == "missed"
                continue

            if restart == "penalty":
                taker = _penalty_taker(attacker, second)
                taker_slot = attacker.slot_of(taker)
                outcome, ball_to = _one_on_one_result(
                    taker, defender.goalkeeper, PENALTY_GOAL, PENALTY_GOAL_MAX, rng
                )
                result.events.append(MatchEvent(
                    second, attacker.side, "attack",
                    path=(taker_slot,), slot=taker_slot, outcome=outcome, style="penalty", ball_to=ball_to,
                ))
                if outcome == "goal":
                    if attacker is home:
                        result.home_goals += 1
                    else:
                        result.away_goals += 1
                owner, first_holder, style = _after_shot(attacker, defender, outcome, ball_to, details, second)
                second = round(second + _duration(outcome, details, second, end, restart), 1)
                restart = _restart_of(outcome, ball_to)
                ball_out = outcome == "missed"
                continue

            counts = KICK_IN_PASSES if restart == "kick_in" else None
            passes = _build_up(attacker, details, second, style, first_holder, counts)

            can_foul = (
                restart is None
                and second >= defender.excluded_until
                and second + DURATIONS["foul"] + DURATION_SPREAD + MIN_ACTIONS[None] <= end
            )
            if can_foul and rng.random() < FOUL_CHANCE * defender.mentality.foul:
                victim = attacker.slots[passes[-1]]
                fouler_slot = defender.slot_of(_marker_of(defender, victim, details, second))
                free_kick = _build_up(attacker, details, second, "build", victim, RESTART_PASSES)
                result.events.append(MatchEvent(
                    second, attacker.side, "attack",
                    path=tuple(passes), slot=fouler_slot, outcome="foul", style=style,
                ))
                result.events.append(MatchEvent(second, attacker.side, "free_kick", path=tuple(free_kick)))
                start = round(second + _duration("foul", details, second, end), 1)
                defender.excluded_until = start + EXCLUSION_SECONDS
                defender.excluded_slot = fouler_slot
                result.events.append(MatchEvent(start, defender.side, "exclusion", slot=fouler_slot))
                first_holder = attacker.slots[free_kick[-1]]
                style = "build"
                second = start
                continue

            attack = attacker.attack * attacker.factor(second)
            defense = defender.defense * defender.factor(second)

            chance = BASE_CHANCE * attack / (attack + defense)
            chance *= attacker.mentality.shot * defender.mentality.allow
            if style == "counter":
                chance *= defender.mentality.counter
            if style == "rebound":
                chance *= REBOUND_BOOST

            if rng.random() >= chance:
                keep_mid = attacker.midfield * attacker.factor(second)
                press_mid = defender.midfield * defender.factor(second)
                if attacker is home:
                    keep_mid *= HOME_ADVANTAGE
                else:
                    press_mid *= HOME_ADVANTAGE

                loss = LOSS_FACTOR * press_mid / (keep_mid + press_mid) / attacker.mentality.keep
                tempo = attacker.mentality.tempo
                if rng.random() >= loss:
                    ball_to = "kick_in" if details.random() < KEPT_OUT_SHARE else None
                    result.events.append(MatchEvent(
                        second, attacker.side, "attack",
                        path=tuple(passes), slot=passes[-1], outcome="kept", style=style, ball_to=ball_to,
                    ))
                    first_holder = attacker.slots[passes[-1]]
                    if ball_to == "kick_in":
                        first_holder = _collector(attacker, details, second, TAKER_WEIGHTS)
                    style = "build"
                    second = round(second + _duration("kept", details, second, end, restart, DURATIONS["kept"] * (tempo - 1)), 1)
                    restart = ball_to
                    continue

                interceptor = _marker_of(defender, attacker.slots[passes[-1]], details, second)
                result.events.append(MatchEvent(
                    second, attacker.side, "attack",
                    path=tuple(passes), slot=defender.slot_of(interceptor), outcome="lost", style=style,
                ))
                owner, first_holder, style = defender, interceptor, "counter"
                second = round(second + _duration("lost", details, second, end, restart, DURATIONS["lost"] * (tempo - 1)), 1)
                restart = None
                continue

            candidates = attacker.available(second)
            shooter_weights = COUNTER_SHOOTER_WEIGHTS if style == "counter" else SHOOTER_WEIGHTS
            shooter = rng.choices(candidates, weights=[shooter_weights[p.position] for p in candidates])[0]
            shooter_slot = attacker.slot_of(shooter)
            breakaway = (
                restart is None
                and end - second >= BREAKAWAY_MIN
                and rng.random() < BREAKAWAY_SHARE.get(style, 0)
            )
            shot_style = style
            if breakaway:
                shot_style = "breakaway"
            elif style == "build":
                if shooter.position == "DF" or (shooter.position == "MF" and details.random() < MF_LONG_SHARE):
                    shot_style = "long"
                elif details.random() < WING_SHARE:
                    shot_style = "wing"

            if breakaway and passes == [shooter_slot]:
                mates = [p for p in candidates if p is not shooter]
                passes.append(attacker.slot_of(details.choice(mates)))
            if passes[-1] != shooter_slot:
                passes.append(shooter_slot)
            can_foul = (
                restart is None
                and second + DURATIONS["penalty"] + DURATION_SPREAD + MIN_ACTIONS["penalty"] <= end
            )
            if can_foul and rng.random() < PENALTY_SHARE.get(shot_style, 0) * defender.mentality.foul:
                fouler = _marker_of(defender, shooter, details, second)
                fouler_slot = defender.slot_of(fouler)
                result.events.append(MatchEvent(
                    second, attacker.side, "attack",
                    path=tuple(passes), slot=fouler_slot, outcome="penalty", style=shot_style,
                ))
                start = round(second + _duration("penalty", details, second, end), 1)
                if second >= defender.excluded_until and rng.random() < PENALTY_EXCLUSION:
                    defender.excluded_until = start + EXCLUSION_SECONDS
                    defender.excluded_slot = fouler_slot
                    result.events.append(MatchEvent(start, defender.side, "exclusion", slot=fouler_slot))
                first_holder, style, restart = None, "build", "penalty"
                second = start
                continue

            if breakaway:
                outcome, ball_to = _one_on_one_result(
                    shooter, defender.goalkeeper, BREAKAWAY_GOAL, BREAKAWAY_GOAL_MAX, rng
                )
            else:
                outcome, ball_to = _shot_result(shooter, defender.goalkeeper, BASE_GOAL, rng)

            path = tuple(passes)

            result.events.append(MatchEvent(
                second, attacker.side, "attack",
                path=path, slot=shooter_slot, outcome=outcome, style=shot_style, ball_to=ball_to,
            ))
            if outcome == "goal":
                if attacker is home:
                    result.home_goals += 1
                else:
                    result.away_goals += 1

            owner, first_holder, style = _after_shot(attacker, defender, outcome, ball_to, details, second)
            extra = BREAKAWAY_TIME if breakaway else 0.0
            second = round(second + _duration(outcome, details, second, end, restart, extra), 1)
            restart = _restart_of(outcome, ball_to)
            ball_out = outcome == "missed"

    home.play_until(2 * HALF_SECONDS)
    away.play_until(2 * HALF_SECONDS)
    result.home_fitness = [p.fitness for p in home.starters]
    result.away_fitness = [p.fitness for p in away.starters]
    for substitution, player in entered:
        substitution.fitness = player.fitness
        result.substitutions.append(substitution)
    return result