from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.api.schemas import ClubSummary, ClubDetail, PlayerOut
from app.core.lineup import POSITION_ORDER
from app.db.models import Club
from app.services.manager_service import free_clubs


router = APIRouter(prefix="/clubs", tags=["clubs"])


def average_rating(club):
    if not club.players:
        return 0.0
    return round(sum(p.rating for p in club.players) / len(club.players), 1)


def to_summary(club):
    return ClubSummary(
        id=club.id,
        name=club.name,
        short_name=club.short_name,
        kit=club.kit,
        average_rating=average_rating(club),
        has_manager=club.manager is not None,
    )


def to_detail(club):
    players = sorted(club.players, key=lambda p: (POSITION_ORDER.index(p.position), -p.rating))
    return ClubDetail(
        id=club.id,
        name=club.name,
        short_name=club.short_name,
        kit=club.kit,
        formation=club.formation,
        average_rating=average_rating(club),
        manager=club.manager.username if club.manager else None,
        players=[PlayerOut.model_validate(p) for p in players],
    )


@router.get("", response_model=list[ClubSummary])
def list_clubs(db: Session = Depends(get_db)):
    clubs = db.scalars(select(Club).order_by(Club.name)).all()
    return [to_summary(club) for club in clubs]


@router.get("/free", response_model=list[ClubSummary])
def list_free_clubs(db: Session = Depends(get_db)):
    return [to_summary(club) for club in free_clubs(db)]


@router.get("/{club_id}", response_model=ClubDetail)
def get_club(club_id: int, db: Session = Depends(get_db)):
    club = db.get(Club, club_id)
    if club is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Klub ne postoji.")
    return to_detail(club)