from datetime import date, timedelta

from app.core.squads import CLUBS, SQUADS
from app.db.models import Club, Player


SEASON_START = date(2026, 7, 1)


def random_birth_date(rng):
    age_in_days = rng.randint(18 * 365, 35 * 365)
    return SEASON_START - timedelta(days=age_in_days)


def create_club(name, short_name, color, league, rng):
    club = Club(name=name, short_name=short_name, color=color, league=league)
    for position, players in SQUADS[short_name].items():
        for first_name, last_name, rating in players:
            club.players.append(Player(
                first_name=first_name,
                last_name=last_name,
                birth_date=random_birth_date(rng),
                position=position,
                rating=rating,
            ))
    return club


def missing_clubs(league, rng):
    existing = {club.short_name for club in league.clubs}
    return [create_club(*club, league, rng) for club in CLUBS if club[1] not in existing]
