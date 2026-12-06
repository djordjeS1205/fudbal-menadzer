from sqlalchemy import delete

from app.db.base import SessionLocal
from app.db.models import Fixture, Season


with SessionLocal() as session:
    session.execute(delete(Fixture))
    session.execute(delete(Season))
    session.commit()

print("Sve sezone obrisane.")