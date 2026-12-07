from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.db.base import SessionLocal
from app.db.models import Manager
from app.api.security import decode_access_token


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_db():
    with SessionLocal() as session:
        yield session


def get_current_manager(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Manager:
    manager_id = decode_access_token(token)
    manager = db.get(Manager, manager_id) if manager_id else None
    if manager is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Niste prijavljeni ili je token istekao.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return manager