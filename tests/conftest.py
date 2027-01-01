import os

os.environ.setdefault("SECRET_KEY", "test-secret-key-za-testove-mora-biti-dugacak-32")

from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.api.main import app
from app.db.base import Base
from app.db.models import League, Club, Player


SQUAD = {"GK": 2, "DF": 4, "MF": 3, "FW": 3}
PASSWORD = "lozinka123"


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine)

    with TestingSession() as session:
        league = League(name="Test liga")
        for i in range(1, 5):
            club = Club(name=f"Klub {i}", short_name=f"K{i}", league=league)
            for position, count in SQUAD.items():
                for j in range(count):
                    club.players.append(Player(
                        first_name="Test",
                        last_name=f"{position}{j}",
                        birth_date=date(2000, 1, 1),
                        position=position,
                        rating=10 + j,
                    ))
        session.add(league)
        session.commit()
        yield session

    engine.dispose()


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def login(client):
    def _login(username="menadzer"):
        client.post("/auth/register", json={"username": username, "password": PASSWORD})
        response = client.post("/auth/login", data={"username": username, "password": PASSWORD})
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _login


@pytest.fixture
def manager_with_club(client, login):
    headers = login()
    club_id = client.get("/clubs").json()[0]["id"]
    client.post("/me/club", json={"club_id": club_id}, headers=headers)
    return headers


def pick_lineup(players, counts):
    picked = []
    for position, count in counts.items():
        ids = [p["id"] for p in players if p["position"] == position][:count]
        picked += [{"id": player_id, "position": position} for player_id in ids]
    return picked