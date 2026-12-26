from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.api.schemas import FixtureDetail, FixtureOut, LineupSlotOut, MatchEventOut
from app.db.models import Fixture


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
            position=entry.player.position,
            rating=entry.player.rating,
        )
        for entry in fixture.lineups
        if entry.club_id == club_id
    ]


@router.get("/{fixture_id}", response_model=FixtureDetail)
def get_fixture(fixture_id: int, db: Session = Depends(get_db)):
    fixture = db.get(Fixture, fixture_id)
    if fixture is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utakmica ne postoji.")

    return FixtureDetail(
        **FixtureOut.model_validate(fixture).model_dump(),
        events=[to_event(fixture, e) for e in fixture.events],
        home_lineup=lineup_of(fixture, fixture.home_club_id),
        away_lineup=lineup_of(fixture, fixture.away_club_id),
    )