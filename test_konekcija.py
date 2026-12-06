import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()  # učitava DATABASE_URL iz .env fajla
engine = create_engine(os.getenv("DATABASE_URL"))

with engine.connect() as conn:
    verzija = conn.execute(text("SELECT VERSION()")).scalar()
    baza = conn.execute(text("SELECT DATABASE()")).scalar()
    print("Povezano!")
    print("Verzija servera:", verzija)
    print("Baza:", baza)