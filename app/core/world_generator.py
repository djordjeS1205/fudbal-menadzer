from app.core.squads import CLUBS, SQUADS
from app.db.models import Club, Player


def create_club(name, short_name, color, league):
    club = Club(name=name, short_name=short_name, color=color, league=league)
    for position, players in SQUADS[short_name].items():
        for first_name, last_name, rating in players:
            club.players.append(Player(
                first_name=first_name,
                last_name=last_name,
                position=position,
                rating=rating,
            ))
    return club


def missing_clubs(league):
    existing = {club.short_name for club in league.clubs}
    return [create_club(*club, league) for club in CLUBS if club[1] not in existing]
