from datetime import date

from sqlalchemy import select

from app.db.base import SessionLocal
from app.db.models import League, Club, Player


with SessionLocal() as session:
    liga = League(name="Prva liga")

    leominster = Club(name="FC Leominster", short_name="LEO", league=liga)
    morava = Club(name="FK Morava", short_name="MOR", budget=750_000, league=liga)

    leominster.players = [
        Player(first_name="Oliver", last_name="Bennett", birth_date=date(1999, 4, 15), position="GK", rating=16),
        Player(first_name="Harry", last_name="Collins", birth_date=date(2002, 9, 22), position="GK", rating=14),

        Player(first_name="Jack", last_name="Harrison", birth_date=date(1998, 2, 11), position="DF", rating=12),
        Player(first_name="William", last_name="Turner", birth_date=date(2000, 6, 18), position="DF", rating=15),
        Player(first_name="Charlie", last_name="Mitchell", birth_date=date(2001, 11, 3), position="DF", rating=11),

        Player(first_name="Thomas", last_name="Parker", birth_date=date(1999, 8, 27), position="MF", rating=18),
        Player(first_name="George", last_name="Foster", birth_date=date(2002, 1, 14), position="MF", rating=15),
        Player(first_name="Daniel", last_name="Reynolds", birth_date=date(2000, 5, 9), position="MF", rating=17),

        Player(first_name="James", last_name="Crawford", birth_date=date(1998, 12, 6), position="FW", rating=9),
        Player(first_name="Edward", last_name="Morgan", birth_date=date(2001, 3, 25), position="FW", rating=16),
    ]
    morava.players = [
        Player(first_name="Luka", last_name="Stojanovic", birth_date=date(1999, 4, 12), position="GK", rating=16),
        Player(first_name="Stefan", last_name="Milosevic", birth_date=date(2001, 8, 23), position="GK", rating=14),

        Player(first_name="Nemanja", last_name="Petrovic", birth_date=date(1998, 2, 17), position="DF", rating=17),
        Player(first_name="Lazar", last_name="Sreckovic", birth_date=date(2003, 5, 31), position="DF", rating=19),
        Player(first_name="Filip", last_name="Nikolic", birth_date=date(2002, 10, 5), position="DF", rating=16),
        Player(first_name="Milos", last_name="Pavlovic", birth_date=date(1999, 12, 28), position="DF", rating=18),

        Player(first_name="Aleksa", last_name="Ilic", birth_date=date(2001, 3, 14), position="MF", rating=17),
        Player(first_name="Andrej", last_name="Markovic", birth_date=date(2000, 7, 19), position="MF", rating=16),

        Player(first_name="Ognjen", last_name="Djordjevic", birth_date=date(1998, 9, 8), position="FW", rating=19),
        Player(first_name="Uros", last_name="Stankovic", birth_date=date(2002, 5, 21), position="FW", rating=18),
    ]

    session.add(liga)
    session.commit()


with SessionLocal() as session:
    liga = session.scalars(select(League)).first()
    print(liga.name)
    for klub in liga.clubs:
        print(f"  {klub.name} ({klub.short_name}) - budzet {klub.budget}")
        for igrac in klub.players:
            print(f"    {igrac.position} {igrac.first_name} {igrac.last_name}, rating {igrac.rating}")