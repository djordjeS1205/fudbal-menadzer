from sqlalchemy import select

from app.db.models import Manager, Club
from app.core.auth import hash_password, verify_password


def register(session, username, password):
    existing = session.scalars(select(Manager).where(Manager.username == username)).first()
    if existing:
        return None
    manager = Manager(username=username, password_hash=hash_password(password))
    session.add(manager)
    return manager


def login(session, username, password):
    manager = session.scalars(select(Manager).where(Manager.username == username)).first()
    if manager and verify_password(password, manager.password_hash):
        return manager
    return None


def free_clubs(session):
    return session.scalars(select(Club).where(~Club.manager.has()).order_by(Club.name)).all()


def take_club(manager, club):
    manager.club = club