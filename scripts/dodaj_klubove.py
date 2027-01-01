import random

from sqlalchemy import select

from app.db.base import SessionLocal
from app.db.models import League, Club
from app.core.world_generator import missing_clubs


rng = random.Random(42)

with SessionLocal() as session:
    league = session.scalars(select(League)).first()
    session.add_all(missing_clubs(league, rng))
    session.commit()


with SessionLocal() as session:
    for club in session.scalars(select(Club)):
        average = sum(p.rating for p in club.players) / len(club.players)
        print(f"{club.name:<16} {club.short_name}  {len(club.players)} igraca  prosek {average:.1f}")
