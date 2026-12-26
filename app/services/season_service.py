from sqlalchemy import select

from app.db.models import Season, Fixture, FixtureEvent, FixtureLineup
from app.core.schedule import round_robin
from app.services.lineup_service import get_lineup
from app.core.match_engine import simulate_match
from app.core.standings import compute_standings


def create_season(session, league, year):
    season = Season(league=league, year=year)
    session.add(season)
    club_ids = [club.id for club in league.clubs]
    for round_number, pairs in enumerate(round_robin(club_ids), start=1):
        for home_id, away_id in pairs:
            season.fixtures.append(
                Fixture(round=round_number, home_club_id=home_id, away_club_id=away_id)
            )
    return season


def total_rounds(season):
    return max(fixture.round for fixture in season.fixtures)


def play_round(session, season, rng):
    fixtures = session.scalars(
        select(Fixture).where(
            Fixture.season_id == season.id,
            Fixture.round == season.current_round,
        )
    ).all()

    results = []
    for fixture in fixtures:
        result = simulate_match(
            get_lineup(fixture.home_club),
            get_lineup(fixture.away_club),
            rng,
        )
        fixture.home_goals = result.home_goals
        fixture.away_goals = result.away_goals
        fixture.played = True
        for event in result.events:
            club_id = fixture.home_club_id if event.team == "home" else fixture.away_club_id
            fixture.events.append(FixtureEvent(
                time=round(event.second * 10),
                club_id=club_id,
                type=event.type,
                path=",".join(str(s) for s in event.path) if event.path else None,
                slot=event.slot,
                outcome=event.outcome,
                style=event.style,
                ball_to=event.ball_to,
            ))

        for club_id, lineup in (
            (fixture.home_club_id, result.home_lineup),
            (fixture.away_club_id, result.away_lineup),
        ):
            for slot, player in enumerate(lineup):
                fixture.lineups.append(FixtureLineup(club_id=club_id, slot=slot, player_id=player.id))
        results.append((fixture, result))

    season.current_round += 1
    return results


def get_standings(session, season):
    clubs = {club.id: club for club in season.league.clubs}
    played = session.scalars(
        select(Fixture).where(
            Fixture.season_id == season.id,
            Fixture.played.is_(True),
        )
    ).all()
    results = [(f.home_club_id, f.away_club_id, f.home_goals, f.away_goals) for f in played]
    rows = compute_standings(clubs.keys(), results)
    return [(clubs[row.club_id], row) for row in rows]

def get_current_season(session):
    return session.scalars(select(Season).order_by(Season.id.desc())).first()