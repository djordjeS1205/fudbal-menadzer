import random

from sqlalchemy import select

from app.db.base import SessionLocal
from app.db.models import League, Season
from app.services.season_service import create_season, play_round, get_standings, total_rounds


def print_standings(session, season):
    print(f"\n{'#':>2}  {'Klub':<16} {'U':>2} {'P':>2} {'N':>2} {'I':>2}  {'Golovi':>6} {'GR':>4} {'Bod':>4}")
    for position, (club, row) in enumerate(get_standings(session, season), start=1):
        goals = f"{row.goals_for}:{row.goals_against}"
        print(
            f"{position:>2}  {club.name:<16} {row.played:>2} {row.wins:>2} {row.draws:>2} {row.losses:>2}"
            f"  {goals:>6} {row.goal_difference:>+4} {row.points:>4}"
        )


rng = random.Random()

with SessionLocal() as session:
    season = session.scalars(select(Season).order_by(Season.id.desc())).first()
    if season is None:
        league = session.scalars(select(League)).first()
        season = create_season(session, league, 2026)
        session.commit()
        print(f"Nova sezona {season.year}: {total_rounds(season)} kola")

    last_round = total_rounds(season)

    while season.current_round <= last_round:
        prompt = f"\nKolo {season.current_round}/{last_round} - [Enter] odigraj, [t] tabela, [q] izlaz: "
        command = input(prompt).strip().lower()
        if command == "q":
            break
        if command == "t":
            print_standings(session, season)
            continue

        round_number = season.current_round
        fixtures = play_round(session, season, rng)
        session.commit()

        print(f"\nRezultati {round_number}. kola:")
        for f in fixtures:
            print(f"  {f.home_club.name:>16}  {f.home_goals} : {f.away_goals}  {f.away_club.name}")

    if season.current_round > last_round:
        standings = get_standings(session, season)
        print("\nSezona je zavrsena!")
        print_standings(session, season)
        print(f"\nSampion: {standings[0][0].name}")