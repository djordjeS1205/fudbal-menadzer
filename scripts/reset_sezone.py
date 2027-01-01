from sqlalchemy import delete

from app.db.base import SessionLocal
from app.db.models import Fixture, FixtureEvent, FixtureLineup, MatchSubstitution, Season


with SessionLocal() as session:
    session.execute(delete(FixtureEvent))
    session.execute(delete(MatchSubstitution))
    session.execute(delete(FixtureLineup))
    session.execute(delete(Fixture))
    session.execute(delete(Season))
    session.commit()

print("Sve sezone obrisane.")