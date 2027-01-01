import random

from sqlalchemy import select

from app.db.base import SessionLocal
from app.db.models import League, Club
from app.core.world_generator import NEW_CLUBS, create_club


rng = random.Random(42)

with SessionLocal() as session:
    league = session.scalars(select(League)).first()
    existing_names = {club.name for club in league.clubs}

    for name, short_name, country, color in NEW_CLUBS:
        if name not in existing_names:
            session.add(create_club(name, short_name, country, color, league, rng))

    session.commit()


with SessionLocal() as session:
    for club in session.scalars(select(Club)):
        average = sum(p.rating for p in club.players) / len(club.players)
        print(f"{club.name:<16} {club.short_name}  {len(club.players)} igraca  prosek {average:.1f}")