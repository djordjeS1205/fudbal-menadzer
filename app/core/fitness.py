FULL_FITNESS = 100
MATCH_SECONDS = 240
MATCH_COSTS = {"GK": 10.0, "DF": 30.0, "MF": 34.5, "FW": 30.0}
RECOVERY = 20
REST_BONUS = 15
BASE_SHARE = 0.7


def rating_share(fitness):
    return BASE_SHARE + (1 - BASE_SHARE) * fitness / FULL_FITNESS


def fitness_cost(position, seconds):
    return MATCH_COSTS[position] * seconds / MATCH_SECONDS


def recover(fitness, played_share):
    return min(FULL_FITNESS, round(fitness + RECOVERY + REST_BONUS * (1 - played_share)))
