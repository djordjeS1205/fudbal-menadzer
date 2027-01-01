import random

from sqlalchemy import select

from app.db.models import Season, Fixture, FixtureEvent, FixtureLineup, MatchSubstitution
from app.core.fitness import FULL_FITNESS, MATCH_SECONDS, recover
from app.core.lineup import LineupPlayer, can_play
from app.core.schedule import round_robin
from app.services.lineup_service import get_lineup
from app.core.match_engine import EXCLUSION_SECONDS, simulate_match
from app.core.mentality import mentality_before_match
from app.core.standings import compute_standings


MAX_SUBSTITUTIONS = 3


def create_season(session, league, year):
    season = Season(league=league, year=year)
    session.add(season)
    for club in league.clubs:
        for player in club.players:
            player.fitness = FULL_FITNESS
    club_ids = [club.id for club in league.clubs]
    for round_number, pairs in enumerate(round_robin(club_ids), start=1):
        for home_id, away_id in pairs:
            season.fixtures.append(
                Fixture(round=round_number, home_club_id=home_id, away_club_id=away_id)
            )
    return season


def total_rounds(season):
    return max(fixture.round for fixture in season.fixtures)


def average_rating(lineup):
    return sum(entry.current_rating for entry in lineup) / len(lineup)


def starting_mentality(club, own, rival):
    if club.manager is not None:
        return club.mentality
    return mentality_before_match(average_rating(own), average_rating(rival))


def run_fixture(fixture, home_lineup, away_lineup, changes=(), substitutions=()):
    return simulate_match(
        home_lineup,
        away_lineup,
        random.Random(fixture.seed),
        fixture.home_mentality,
        fixture.away_mentality,
        home_automatic=fixture.home_club.manager is None,
        away_automatic=fixture.away_club.manager is None,
        changes=changes,
        substitutions=substitutions,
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


def store_fitness(fixture, result):
    fitness = {fixture.home_club_id: result.home_fitness, fixture.away_club_id: result.away_fitness}
    for entry in fixture.lineups:
        entry.fitness_end = round(round(fitness[entry.club_id][entry.slot], 3))

    done = {item.source.player.id: item for item in result.substitutions}
    for entry in fixture.substitutions:
        item = done.get(entry.player.id)
        entry.time = round(item.second * 10) if item else None
        entry.fitness_end = round(round(item.fitness, 3)) if item else entry.fitness


def stints(fixture):
    done = sorted((e for e in fixture.substitutions if e.time is not None), key=lambda e: e.time)
    by_slot = {(e.club_id, e.slot): [(e, 0)] for e in fixture.lineups}
    for entry in done:
        by_slot[entry.club_id, entry.slot].append((entry, entry.time))
    result = []
    for entries in by_slot.values():
        ends = [start for _, start in entries[1:]] + [MATCH_SECONDS * 10]
        result += [(entry, start, end) for (entry, start), end in zip(entries, ends)]
    return result


def player_in_slot(fixture, club_id, slot, time):
    return next(
        (entry.player_id for entry, start, end in stints(fixture)
         if (entry.club_id, entry.slot) == (club_id, slot) and start <= time < end),
        None,
    )


def recover_players(fixture):
    played = {
        entry.player_id: (entry.fitness_end, (end - start) / (MATCH_SECONDS * 10))
        for entry, start, end in stints(fixture)
    }
    for club in (fixture.home_club, fixture.away_club):
        for player in club.players:
            if player.id in played:
                player.fitness = recover(*played[player.id])
            else:
                player.fitness = recover(player.fitness, 0)


def finish_fixture(fixture):
    goals = [e for e in fixture.events if e.type == "attack" and e.outcome == "goal"]
    fixture.home_goals = sum(e.club_id == fixture.home_club_id for e in goals)
    fixture.away_goals = sum(e.club_id == fixture.away_club_id for e in goals)
    fixture.played = True
    fixture.live = False
    recover_players(fixture)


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
                    club_id=club_id, slot=slot, player=entry.player, player_id=entry.player.id,
                    position=entry.position, fitness=entry.fitness,
                ))
        store_fitness(fixture, result)

        if live_club_id in (fixture.home_club_id, fixture.away_club_id):
            fixture.live = True
        else:
            finish_fixture(fixture)
        results.append((fixture, result))

    season.current_round += 1
    return results


def manager_changes(fixture):
    clubs = {club.id: club for club in (fixture.home_club, fixture.away_club)}
    return [
        event for event in fixture.events
        if event.type == "mentality" and clubs[event.club_id].manager is not None
    ]


def replay(fixture, changes, second):
    def side(club_id):
        return "home" if club_id == fixture.home_club_id else "away"

    lineups = {fixture.home_club_id: [], fixture.away_club_id: []}
    for entry in sorted(fixture.lineups, key=lambda e: e.slot):
        lineups[entry.club_id].append(LineupPlayer(entry.player, entry.position, entry.fitness))

    places = {(entry.club_id, entry.slot): entry.position for entry in fixture.lineups}
    result = run_fixture(
        fixture,
        lineups[fixture.home_club_id],
        lineups[fixture.away_club_id],
        [(time / 10, side(changed_id), style) for time, changed_id, style in changes],
        [
            (
                entry.requested / 10, side(entry.club_id), entry.slot,
                LineupPlayer(entry.player, places[entry.club_id, entry.slot], entry.fitness),
            )
            for entry in fixture.substitutions
        ],
    )
    fixture.clock = round(second * 10)
    store_events(fixture, result)
    store_fitness(fixture, result)


def change_mentality(fixture, club_id, mentality, second):
    changes = [
        (event.time, event.club_id, event.style) for event in manager_changes(fixture)
        if event.club_id != club_id or event.time / 10 < second
    ]
    replay(fixture, changes + [(second * 10, club_id, mentality)], second)


def substitution_error(fixture, club, slot, player, others, time):
    if slot is None:
        return "Igrac koji izlazi nije na terenu."
    if player is None:
        return None
    if any(
        event.type == "exclusion" and event.club_id == club.id and event.slot == slot
        and event.time <= time < event.time + EXCLUSION_SECONDS * 10
        for event in fixture.events
    ):
        return "Iskljuceni igrac ne moze da se zameni."
    if len(others) >= MAX_SUBSTITUTIONS:
        return "Iskoristili ste sve izmene."
    if player.id in {entry.player_id for entry in [*fixture.lineups, *others]}:
        return "Igrac je vec ucestvovao u utakmici."
    place = next(e.position for e in fixture.lineups if e.club_id == club.id and e.slot == slot)
    if not can_play(player, place):
        return "Golmana moze da zameni samo golman."
    return None


def change_player(fixture, club, player_out_id, player, second):
    time = round(second * 10)
    own = [entry for entry in fixture.substitutions if entry.club_id == club.id]
    slot = next(
        (e.slot for e in fixture.lineups
         if e.club_id == club.id and player_in_slot(fixture, club.id, e.slot, time) == player_out_id),
        None,
    )
    waiting = [e for e in own if e.slot == slot and (e.time is None or e.time > time)]
    error = substitution_error(fixture, club, slot, player, [e for e in own if e not in waiting], time)
    if error:
        return error

    for entry in waiting:
        fixture.substitutions.remove(entry)
    if player is not None:
        fixture.substitutions.append(MatchSubstitution(
            club_id=club.id, slot=slot, player=player, player_id=player.id,
            requested=time, fitness=player.fitness, fitness_end=player.fitness,
        ))
    changes = [(event.time, event.club_id, event.style) for event in manager_changes(fixture)]
    replay(fixture, changes, second)
    return None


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