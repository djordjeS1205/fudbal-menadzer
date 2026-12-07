from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.api.schemas import FixtureDetail, FixtureOut, MatchEventOut
from app.db.models import Fixture


router = APIRouter(prefix="/fixtures", tags=["fixtures"])


@router.get("/{fixture_id}", response_model=FixtureDetail)
def get_fixture(fixture_id: int, db: Session = Depends(get_db)):
    fixture = db.get(Fixture, fixture_id)
    if fixture is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utakmica ne postoji.")

    events = [
        MatchEventOut(
            second=e.second,
            club_id=e.club_id,
            side="home" if e.club_id == fixture.home_club_id else "away",
            type=e.type,
        )
        for e in fixture.events
    ]
    return FixtureDetail(**FixtureOut.model_validate(fixture).model_dump(), events=events)