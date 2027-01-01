from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy import select, or_
from app.api.deps import get_db, get_current_manager
from app.api.schemas import ClubDetail, TakeClubRequest, LineupOut, LineupRequest, LineupPlayerOut, PlayerOut, FixtureOut
from app.core.lineup import LineupPlayer, POSITION_ORDER
from app.services.lineup_service import get_lineup, save_lineup, saved_lineup
from app.api.routers.clubs import to_detail
from app.db.models import Club, Manager, Fixture
from app.services.manager_service import take_club
from app.api.routers.seasons import require_current_season

router = APIRouter(prefix="/me", tags=["me"])


def require_club(manager):
    if manager.club is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nemate klub. Izaberite klub preko POST /me/club.",
        )
    return manager.club


@router.post("/club", response_model=ClubDetail)
def choose_club(
    data: TakeClubRequest,
    manager: Manager = Depends(get_current_manager),
    db: Session = Depends(get_db),
):
    if manager.club is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Vec upravljate klubom {manager.club.name}.",
        )

    club = db.get(Club, data.club_id)
    if club is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Klub ne postoji.")
    if club.manager is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Klub je zauzet.")

    take_club(manager, club)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Klub je zauzet.")

    return to_detail(club)


@router.get("/club", response_model=ClubDetail)
def my_club(manager: Manager = Depends(get_current_manager)):
    return to_detail(require_club(manager))

def to_lineup(club):
    automatic = saved_lineup(club) is None
    players = sorted(get_lineup(club), key=lambda p: POSITION_ORDER.index(p.position))
    return LineupOut(
        formation=None if automatic else club.formation,
        automatic=automatic,
        mentality=club.mentality,
        players=[
            LineupPlayerOut(
                **PlayerOut.model_validate(entry.player).model_dump(),
                lineup_position=entry.position,
                lineup_rating=entry.shown_rating,
            )
            for entry in players
        ],
    )


@router.get("/lineup", response_model=LineupOut)
def my_lineup(manager: Manager = Depends(get_current_manager)):
    return to_lineup(require_club(manager))


@router.put("/lineup", response_model=LineupOut)
def update_lineup(
    data: LineupRequest,
    manager: Manager = Depends(get_current_manager),
    db: Session = Depends(get_db),
):
    club = require_club(manager)
    by_id = {p.id: p for p in club.players}

    missing = [item.id for item in data.players if item.id not in by_id]
    if missing:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Igraci {missing} nisu u vasem klubu.",
        )

    lineup = [LineupPlayer(by_id[item.id], item.position) for item in data.players]
    error = save_lineup(club, data.formation, lineup, data.mentality)
    if error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=error)

    db.commit()
    return to_lineup(club)

@router.get("/fixtures", response_model=list[FixtureOut])
def my_fixtures(manager: Manager = Depends(get_current_manager), db: Session = Depends(get_db)):
    club = require_club(manager)
    season = require_current_season(db)
    fixtures = db.scalars(
        select(Fixture)
        .where(
            Fixture.season_id == season.id,
            or_(Fixture.home_club_id == club.id, Fixture.away_club_id == club.id),
        )
        .order_by(Fixture.round)
    ).all()
    return [FixtureOut.model_validate(f) for f in fixtures]