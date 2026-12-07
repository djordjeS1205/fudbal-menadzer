from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_manager
from app.api.schemas import RegisterRequest, Token, ManagerOut
from app.api.security import create_access_token
from app.db.models import Manager
from app.services.manager_service import register, login


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=ManagerOut, status_code=status.HTTP_201_CREATED)
def register_manager(data: RegisterRequest, db: Session = Depends(get_db)):
    manager = register(db, data.username, data.password)
    if manager is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Korisnicko ime je zauzeto.")
    db.commit()
    db.refresh(manager)
    return manager


@router.post("/login", response_model=Token)
def login_manager(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    manager = login(db, form.username, form.password)
    if manager is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Pogresno korisnicko ime ili lozinka.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=create_access_token(manager.id))


@router.get("/me", response_model=ManagerOut)
def me(manager: Manager = Depends(get_current_manager)):
    return manager