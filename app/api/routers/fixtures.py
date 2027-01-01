from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_manager, get_db
from app.api.schemas import FixtureDetail, FixtureOut, LineupSlotOut, MatchEventOut, MentalityChange, SubstitutionIn, SubstitutionOut
from app.core.lineup import rating_at
from app.db.models import Fixture, Manager, Player
from app.services.season_service import change_mentality, change_player, finish_fixture


router = APIRouter(prefix="/fixtures", tags=["fixtures"])


def to_event(fixture, event):
    return MatchEventOut(
        second=event.time / 10,
        club_id=event.club_id,
        side="home" if event.club_id == fixture.home_club_id else "away",
        type=event.type,
        path=[int(s) for s in event.path.split(",")] if event.path else None,
        slot=event.slot,
        outcome=event.outcome,
        style=event.style,
        ball_to=event.ball_to,
    )


def lineup_of(fixture, club_id):
    return [
        LineupSlotOut(
            slot=entry.slot,
            player_id=entry.player_id,
            first_name=entry.player.first_name,
            last_name=entry.player.last_name,
            position=entry.position,
            rating=rating_at(entry.player, entry.position),
            fitness=entry.fitness,
            fitness_end=entry.fitness_end,
        )
        for entry in fixture.lineups
        if entry.club_id == club_id
    ]


def substitutions_of(fixture):
    places = {(entry.club_id, entry.slot): entry.position for entry in fixture.lineups}
    return [
        SubstitutionOut(
            side="home" if entry.club_id == fixture.home_club_id else "away",
            slot=entry.slot,
            player_id=entry.player_id,
            first_name=entry.player.first_name,
            last_name=entry.player.last_name,
            position=places[entry.club_id, entry.slot],
            rating=rating_at(entry.player, places[entry.club_id, entry.slot]),
            fitness=entry.fitness,
            fitness_end=entry.fitness_end,
            requested=entry.requested / 10,
            second=None if entry.time is None else entry.time / 10,
        )
        for entry in fixture.substitutions
    ]


def require_fixture(db, fixture_id):
    fixture = db.get(Fixture, fixture_id)
    if fixture is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utakmica ne postoji.")
    return fixture


def require_own_fixture(db, fixture_id, manager):
    fixture = require_fixture(db, fixture_id)
    if manager.club_id is None or manager.club_id not in (fixture.home_club_id, fixture.away_club_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Ovo nije vasa utakmica.")
    return fixture


def require_live_fixture(db, fixture_id, manager, second):
    fixture = require_own_fixture(db, fixture_id, manager)
    if not fixture.live:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Utakmica nije u toku.")
    if second < fixture.clock / 10:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Utakmica ne moze da se menja unazad."
        )
    return fixture


def to_fixture_detail(fixture):
    return FixtureDetail(
        **FixtureOut.model_validate(fixture).model_dump(),
        home_mentality=fixture.home_mentality,
        away_mentality=fixture.away_mentality,
        clock=fixture.clock / 10,
        events=[to_event(fixture, e) for e in fixture.events],
        home_lineup=lineup_of(fixture, fixture.home_club_id),
        away_lineup=lineup_of(fixture, fixture.away_club_id),
        substitutions=substitutions_of(fixture),
    )


@router.get("/{fixture_id}", response_model=FixtureDetail)
def get_fixture(fixture_id: int, db: Session = Depends(get_db)):
    return to_fixture_detail(require_fixture(db, fixture_id))


@router.post("/{fixture_id}/mentality", response_model=FixtureDetail)
def update_mentality(
    fixture_id: int,
    data: MentalityChange,
    manager: Manager = Depends(get_current_manager),
    db: Session = Depends(get_db),
):
    fixture = require_live_fixture(db, fixture_id, manager, data.second)
    change_mentality(fixture, manager.club_id, data.mentality, data.second)
    db.commit()
    return to_fixture_detail(fixture)


@router.post("/{fixture_id}/substitution", response_model=FixtureDetail)
def update_player(
    fixture_id: int,
    data: SubstitutionIn,
    manager: Manager = Depends(get_current_manager),
    db: Session = Depends(get_db),
):
    fixture = require_live_fixture(db, fixture_id, manager, data.second)
    player = None
    if data.player_in is not None:
        player = db.get(Player, data.player_in)
        if player is None or player.club_id != manager.club_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Igrac nije u vasem klubu.")

    error = change_player(fixture, manager.club, data.player_out, player, data.second)
    if error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=error)
    db.commit()
    return to_fixture_detail(fixture)


@router.post("/{fixture_id}/finish", response_model=FixtureDetail)
def finish_match(
    fixture_id: int,
    manager: Manager = Depends(get_current_manager),
    db: Session = Depends(get_db),
):
    fixture = require_own_fixture(db, fixture_id, manager)
    if not fixture.live and not fixture.played:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Utakmica nije u toku.")
    if fixture.live:
        finish_fixture(fixture)
        db.commit()
    return to_fixture_detail(fixture)
