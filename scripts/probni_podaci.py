from app.db.base import SessionLocal
from app.db.models import League


with SessionLocal() as session:
    session.add(League(name="Prva liga"))
    session.commit()

print("Liga je napravljena. Klubove dodaje: python -m scripts.dodaj_klubove")
