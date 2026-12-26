from collections import Counter

from sqlalchemy import select

from app.db.models import Club, Fixture, FixtureEvent, FixtureLineup, Player


def assist_slot(event):
    if event.style == "penalty" or not event.path:
        return None
    slots = [int(s) for s in event.path.split(",")]
    if len(slots) < 2 or slots[-2] == event.slot:
        return None
    return slots[-2]


def get_scorers(session, season):
    played = (Fixture.season_id == season.id, Fixture.played.is_(True))
    goals = session.scalars(
        select(FixtureEvent)
        .join(Fixture)
        .where(*played, FixtureEvent.type == "attack", FixtureEvent.outcome == "goal")
    ).all()
    lineups = session.scalars(select(FixtureLineup).join(Fixture).where(*played)).all()
    player_at = {(e.fixture_id, e.club_id, e.slot): e.player_id for e in lineups}

    scored, assisted, club_of = Counter(), Counter(), {}
    for goal in goals:
        for counter, slot in ((scored, goal.slot), (assisted, assist_slot(goal))):
            player_id = player_at.get((goal.fixture_id, goal.club_id, slot))
            if player_id is not None:
                counter[player_id] += 1
                club_of[player_id] = goal.club_id

    if not club_of:
        return []
    players = {p.id: p for p in session.scalars(select(Player).where(Player.id.in_(club_of)))}
    clubs = {c.id: c for c in session.scalars(select(Club).where(Club.id.in_(set(club_of.values()))))}
    rows = [
        (players[player_id], clubs[club_id], scored[player_id], assisted[player_id])
        for player_id, club_id in club_of.items()
    ]
    return sorted(rows, key=lambda row: (-row[2], -row[3], row[0].last_name, row[0].id))
