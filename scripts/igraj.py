import random
import time
from getpass import getpass

from sqlalchemy import select

from app.db.base import SessionLocal
from app.db.models import League, Season
from app.core.lineup import FORMATIONS, LineupPlayer, POSITION_ORDER
from app.core.mentality import MENTALITIES
from app.core.match_engine import MatchEvent, HALF_SECONDS
from app.services.season_service import create_season, play_round, get_standings, total_rounds
from app.services.manager_service import register, login, free_clubs, take_club
from app.services.lineup_service import get_lineup, save_lineup


MENTALITY_LABELS = {"attack": "napad", "control": "kontrola", "defense": "odbrana"}
EVENT_LABELS = {"chance": "sansa", "goal": "GOL!", "exclusion": "iskljucenje (15 s)"}


def ask_number(prompt, maximum):
    while True:
        choice = input(prompt).strip()
        if choice.isdigit() and 1 <= int(choice) <= maximum:
            return int(choice)


def choose_club(session, manager):
    clubs = free_clubs(session)
    print("\nSlobodni klubovi:")
    for i, club in enumerate(clubs, start=1):
        average = sum(p.rating for p in club.players) / len(club.players)
        print(f"  [{i}] {club.name:<16} prosek {average:.1f}")
    take_club(manager, clubs[ask_number("Izaberi klub: ", len(clubs)) - 1])


def login_flow(session):
    while True:
        choice = input("[1] prijava, [2] registracija: ").strip()
        username = input("Korisnicko ime: ").strip()
        password = getpass("Lozinka: ")

        if choice == "2":
            manager = register(session, username, password)
            if manager is None:
                print("Korisnicko ime je zauzeto.\n")
                continue
        else:
            manager = login(session, username, password)
            if manager is None:
                print("Pogresno korisnicko ime ili lozinka.\n")
                continue

        if manager.club is None:
            choose_club(session, manager)
        session.commit()
        return manager


def print_lineup(club):
    lineup = get_lineup(club)
    print(f"\nTrenutni sastav ({club.formation or 'automatski'}):")
    for p in sorted(lineup, key=lambda p: POSITION_ORDER.index(p.position)):
        print(f"  {p.position}  {p.player.first_name} {p.player.last_name} ({p.rating})")


def choose_lineup(club):
    print_lineup(club)

    names = list(FORMATIONS)
    print("\nFormacije:")
    for i, name in enumerate(names, start=1):
        print(f"  [{i}] {name}")
    formation = names[ask_number("Izaberi formaciju: ", len(names)) - 1]

    squad = sorted(club.players, key=lambda p: (POSITION_ORDER.index(p.position), -p.rating))
    print("\nKadar:")
    for i, p in enumerate(squad, start=1):
        print(f"  [{i:>2}] {p.position}  {p.first_name} {p.last_name:<14} {p.rating:>2}")

    needed = FORMATIONS[formation]
    print(f"\nPotrebno: 1 GK, {needed['DF']} DF, {needed['MF']} MF, {needed['FW']} FW")
    raw = input("Unesi 5 brojeva odvojenih razmakom, redom GK, DF, MF, FW: ").split()

    if len(raw) != 5 or not all(x.isdigit() and 1 <= int(x) <= len(squad) for x in raw):
        print("Neispravan unos.")
        return

    mentalities = list(MENTALITIES)
    print("\nTaktika:")
    for i, name in enumerate(mentalities, start=1):
        print(f"  [{i}] {MENTALITY_LABELS[name]}")
    mentality = mentalities[ask_number("Izaberi taktiku: ", len(mentalities)) - 1]

    places = ["GK"] + [position for position, count in needed.items() for _ in range(count)]
    lineup = [LineupPlayer(squad[int(x) - 1], place) for x, place in zip(raw, places)]
    error = save_lineup(club, formation, lineup, mentality)
    print(error or "Sastav sacuvan.")


def print_standings(session, season, my_club_id):
    print(f"\n{'#':>2}  {'Klub':<16} {'U':>2} {'P':>2} {'N':>2} {'I':>2}  {'Golovi':>6} {'GR':>4} {'Bod':>4}")
    for position, (club, row) in enumerate(get_standings(session, season), start=1):
        goals = f"{row.goals_for}:{row.goals_against}"
        marker = "  <- ti" if club.id == my_club_id else ""
        print(
            f"{position:>2}  {club.name:<16} {row.played:>2} {row.wins:>2} {row.draws:>2} {row.losses:>2}"
            f"  {goals:>6} {row.goal_difference:>+4} {row.points:>4}{marker}"
        )


def live_events(result):
    events = []
    for e in result.events:
        if e.type == "attack" and e.outcome in ("goal", "saved", "missed"):
            events.append(MatchEvent(e.second, e.team, "chance"))
            if e.outcome == "goal":
                events.append(MatchEvent(e.second, e.team, "goal"))
        elif e.type == "exclusion":
            events.append(e)
    return events


def play_live(fixture, result, speed):
    names = {"home": fixture.home_club.name, "away": fixture.away_club.name}
    timeline = [MatchEvent(HALF_SECONDS, "", "half_time")] + live_events(result)
    timeline.sort(key=lambda e: (e.second, e.type != "half_time"))
    timeline.append(MatchEvent(2 * HALF_SECONDS, "", "full_time"))

    print(f"\n{names['home']} - {names['away']}  (brzina {speed}x)")
    home_goals = away_goals = 0
    clock = 0

    for event in timeline:
        time.sleep((event.second - clock) / speed)
        clock = event.second
        minutes, seconds = divmod(int(event.second), 60)
        stamp = f"  {minutes}:{seconds:02d}"

        if event.type == "half_time":
            print(f"{stamp}  --- poluvreme ---  {home_goals}:{away_goals}")
        elif event.type == "full_time":
            print(f"{stamp}  --- kraj ---  {home_goals}:{away_goals}")
        else:
            score = ""
            if event.type == "goal":
                if event.team == "home":
                    home_goals += 1
                else:
                    away_goals += 1
                score = f"{home_goals}:{away_goals}"
            print(f"{stamp}  {names[event.team]:<16} {EVENT_LABELS[event.type]:<20} {score}")


rng = random.Random()
speed = 1

with SessionLocal() as session:
    manager = login_flow(session)
    my_club_id = manager.club_id
    print(f"\nUpravljas klubom {manager.club.name}")

    season = session.scalars(select(Season).order_by(Season.id.desc())).first()
    if season is None or season.current_round > total_rounds(season):
        if season is not None:
            print(f"\nSezona {season.year} je zavrsena.")
            print_standings(session, season, my_club_id)
            if input("\n[Enter] nova sezona, [q] izlaz: ").strip().lower() == "q":
                raise SystemExit

        league = session.scalars(select(League)).first()
        year = season.year + 1 if season else 2026
        season = create_season(session, league, year)
        session.commit()
        print(f"\nNova sezona {year}: {total_rounds(season)} kola")

    last_round = total_rounds(season)

    while season.current_round <= last_round:
        prompt = (
            f"\nKolo {season.current_round}/{last_round} - [Enter] odigraj, [s] sastav, "
            f"[t] tabela, [b] brzina ({speed}x), [q] izlaz: "
        )
        command = input(prompt).strip().lower()
        if command == "q":
            break
        if command == "t":
            print_standings(session, season, my_club_id)
            continue
        if command == "s":
            choose_lineup(manager.club)
            session.commit()
            continue
        if command == "b":
            speed = 10 if speed == 1 else 1
            print(f"Brzina prikaza: {speed}x")
            continue

        round_number = season.current_round
        results = play_round(session, season, rng)
        session.commit()

        for fixture, result in results:
            if my_club_id in (fixture.home_club_id, fixture.away_club_id):
                play_live(fixture, result, speed)

        print(f"\nRezultati {round_number}. kola:")
        for f, _ in results:
            marker = "  <- ti" if my_club_id in (f.home_club_id, f.away_club_id) else ""
            print(f"  {f.home_club.name:>16}  {f.home_goals} : {f.away_goals}  {f.away_club.name}{marker}")

    if season.current_round > last_round:
        standings = get_standings(session, season)
        print("\nSezona je zavrsena!")
        print_standings(session, season, my_club_id)
        print(f"\nSampion: {standings[0][0].name}")