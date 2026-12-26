import random

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_manager
from app.api.schemas import SeasonOut, StandingRowOut, FixtureOut, ClubBrief, ScorerOut
from app.db.models import League, Season, Fixture, Manager
from app.services.scorer_service import get_scorers
from app.services.season_service import (
    create_season, play_round, get_standings, total_rounds, get_current_season,
    finish_live_fixtures,
)


router = APIRouter(prefix="/seasons", tags=["seasons"])


def is_finished(season):
    return season.current_round > total_rounds(season)


def require_current_season(db):
    season = get_current_season(db)
    if season is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sezona ne postoji. Napravite je preko POST /seasons.",
        )
    return season


def to_season(season):
    return SeasonOut(
        id=season.id,
        year=season.year,
        current_round=season.current_round,
        total_rounds=total_rounds(season),
        finished=is_finished(season),
    )


def to_standings(db, season):
    return [
        StandingRowOut(
            position=position,
            club=ClubBrief.model_validate(club),
            played=row.played,
            wins=row.wins,
            draws=row.draws,
            losses=row.losses,
            goals_for=row.goals_for,
            goals_against=row.goals_against,
            goal_difference=row.goal_difference,
            points=row.points,
        )
        for position, (club, row) in enumerate(get_standings(db, season), start=1)
    ]


@router.get("/current", response_model=SeasonOut)
def current_season(db: Session = Depends(get_db)):
    return to_season(require_current_season(db))


@router.post(
    "",
    response_model=SeasonOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_manager)],
)
def new_season(db: Session = Depends(get_db)):
    current = get_current_season(db)
    if current is not None and not is_finished(current):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Tekuca sezona jos nije zavrsena.")

    if current is not None:
        finish_live_fixtures(db, current)
    league = db.scalars(select(League)).first()
    year = current.year + 1 if current else 2026
    season = create_season(db, league, year)
    db.commit()
    return to_season(season)


@router.get("/current/standings", response_model=list[StandingRowOut])
def current_standings(db: Session = Depends(get_db)):
    return to_standings(db, require_current_season(db))


@router.get("/current/scorers", response_model=list[ScorerOut])
def current_scorers(limit: int = Query(default=20, ge=1, le=100), db: Session = Depends(get_db)):
    rows = get_scorers(db, require_current_season(db))[:limit]
    return [
        ScorerOut(
            position=position,
            player_id=player.id,
            first_name=player.first_name,
            last_name=player.last_name,
            club=ClubBrief.model_validate(club),
            goals=goals,
            assists=assists,
        )
        for position, (player, club, goals, assists) in enumerate(rows, start=1)
    ]


@router.get("/current/rounds/{round_number}", response_model=list[FixtureOut])
def round_fixtures(round_number: int, db: Session = Depends(get_db)):
    season = require_current_season(db)
    if not 1 <= round_number <= total_rounds(season):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kolo ne postoji.")

    fixtures = db.scalars(
        select(Fixture)
        .where(Fixture.season_id == season.id, Fixture.round == round_number)
        .order_by(Fixture.id)
    ).all()
    return [FixtureOut.model_validate(f) for f in fixtures]


@router.post(
    "/current/rounds/play",
    response_model=list[FixtureOut],
)
def play_current_round(manager: Manager = Depends(get_current_manager), db: Session = Depends(get_db)):
    season = require_current_season(db)
    if is_finished(season):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Sezona je zavrsena. Napravite novu preko POST /seasons.",
        )

    results = play_round(db, season, random.Random(), live_club_id=manager.club_id)
    db.commit()
    return [FixtureOut.model_validate(fixture) for fixture, _ in results]


@router.get("/{season_id}/standings", response_model=list[StandingRowOut])
def season_standings(season_id: int, db: Session = Depends(get_db)):
    season = db.get(Season, season_id)
    if season is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sezona ne postoji.")
    return to_standings(db, season)
