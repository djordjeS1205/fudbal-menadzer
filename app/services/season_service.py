import random

from sqlalchemy import select

from app.db.models import Season, Fixture, FixtureEvent, FixtureLineup
from app.core.lineup import LineupPlayer
from app.core.schedule import round_robin
from app.services.lineup_service import get_lineup
from app.core.match_engine import simulate_match
from app.core.mentality import mentality_before_match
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


def average_rating(players):
    return sum(p.rating for p in players) / len(players)


def starting_mentality(club, own, rival):
    if club.manager is not None:
        return club.mentality
    return mentality_before_match(average_rating(own), average_rating(rival))


def run_fixture(fixture, home_lineup, away_lineup, changes=()):
    return simulate_match(
        home_lineup,
        away_lineup,
        random.Random(fixture.seed),
        fixture.home_mentality,
        fixture.away_mentality,
        home_automatic=fixture.home_club.manager is None,
        away_automatic=fixture.away_club.manager is None,
        changes=changes,
    )


def store_events(fixture, result):
    fixture.events = [
        FixtureEvent(
            time=round(event.second * 10),
            club_id=fixture.home_club_id if event.team == "home" else fixture.away_club_id,
            type=event.type,
            path=",".join(str(s) for s in event.path) if event.path else None,
            slot=event.slot,
            outcome=event.outcome,
            style=event.style,
            ball_to=event.ball_to,
        )
        for event in result.events
    ]


def finish_fixture(fixture):
    goals = [e for e in fixture.events if e.type == "attack" and e.outcome == "goal"]
    fixture.home_goals = sum(e.club_id == fixture.home_club_id for e in goals)
    fixture.away_goals = sum(e.club_id == fixture.away_club_id for e in goals)
    fixture.played = True
    fixture.live = False


def finish_live_fixtures(session, season):
    fixtures = session.scalars(
        select(Fixture).where(Fixture.season_id == season.id, Fixture.live.is_(True))
    ).all()
    for fixture in fixtures:
        finish_fixture(fixture)


def play_round(session, season, rng, live_club_id=None):
    finish_live_fixtures(session, season)
    fixtures = session.scalars(
        select(Fixture).where(
            Fixture.season_id == season.id,
            Fixture.round == season.current_round,
        )
    ).all()

    results = []
    for fixture in fixtures:
        home_lineup = get_lineup(fixture.home_club)
        away_lineup = get_lineup(fixture.away_club)
        fixture.seed = rng.getrandbits(31)
        fixture.home_mentality = starting_mentality(fixture.home_club, home_lineup, away_lineup)
        fixture.away_mentality = starting_mentality(fixture.away_club, away_lineup, home_lineup)
        result = run_fixture(fixture, home_lineup, away_lineup)
        store_events(fixture, result)

        for club_id, lineup in (
            (fixture.home_club_id, result.home_lineup),
            (fixture.away_club_id, result.away_lineup),
        ):
            for slot, entry in enumerate(lineup):
                fixture.lineups.append(FixtureLineup(
                    club_id=club_id, slot=slot, player=entry.player, position=entry.position
                ))

        if live_club_id in (fixture.home_club_id, fixture.away_club_id):
            fixture.live = True
        else:
            finish_fixture(fixture)
        results.append((fixture, result))

    season.current_round += 1
    return results


def change_mentality(fixture, club_id, mentality, second):
    lineups = {fixture.home_club_id: [], fixture.away_club_id: []}
    for entry in sorted(fixture.lineups, key=lambda e: e.slot):
        lineups[entry.club_id].append(LineupPlayer(entry.player, entry.position))

    changes = []
    for event in fixture.events:
        club = fixture.home_club if event.club_id == fixture.home_club_id else fixture.away_club
        if event.type == "mentality" and club.manager is not None:
            if event.club_id != club_id or event.time / 10 < second:
                changes.append((event.time / 10, "home" if club is fixture.home_club else "away", event.style))
    changes.append((second, "home" if club_id == fixture.home_club_id else "away", mentality))

    result = run_fixture(fixture, lineups[fixture.home_club_id], lineups[fixture.away_club_id], changes)
    fixture.clock = round(second * 10)
    store_events(fixture, result)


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