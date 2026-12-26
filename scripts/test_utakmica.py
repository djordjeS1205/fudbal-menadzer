import random

from sqlalchemy import select

from app.db.base import SessionLocal
from app.db.models import Club
from app.core.lineup import best_lineup
from app.core.match_engine import simulate_match


with SessionLocal() as session:
    clubs = session.scalars(select(Club)).all()
    home, away = clubs[0], clubs[1]
    home_lineup = best_lineup(home.players)
    away_lineup = best_lineup(away.players)

    result = simulate_match(home_lineup, away_lineup, random.Random(1))
    print(f"{home.name} - {away.name}")
    for event in result.events:
        minutes, seconds = divmod(int(event.second), 60)
        team = home.short_name if event.team == "home" else away.short_name
        print(f"  {minutes}:{seconds:02d}  {team}  {event.type}")
    print(f"Rezultat: {result.home_goals}:{result.away_goals}\n")

    rng = random.Random(2)
    n = 1000
    wins = draws = losses = goals = 0
    for _ in range(n):
        r = simulate_match(home_lineup, away_lineup, rng)
        goals += r.home_goals + r.away_goals
        if r.home_goals > r.away_goals:
            wins += 1
        elif r.home_goals == r.away_goals:
            draws += 1
        else:
            losses += 1

    print(f"{n} simulacija: pobede {wins}, nereseno {draws}, porazi {losses}, prosek golova {goals / n:.2f}")