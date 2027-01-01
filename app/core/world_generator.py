import random
from datetime import date, timedelta

from app.db.models import Club, Player


NAMES = {
    "Brazil": (
        ["Joao", "Pedro", "Lucas", "Gabriel", "Rafael", "Thiago", "Bruno", "Mateus", "Felipe", "Caio"],
        ["Silva", "Santos", "Oliveira", "Souza", "Pereira", "Costa", "Almeida", "Ferreira", "Rodrigues", "Lima"],
    ),
    "Italija": (
        ["Luca", "Marco", "Matteo", "Alessandro", "Lorenzo", "Davide", "Simone", "Andrea", "Riccardo", "Federico"],
        ["Rossi", "Russo", "Ferrari", "Esposito", "Bianchi", "Romano", "Colombo", "Ricci", "Marino", "Greco"],
    ),
    "Spanija": (
        ["Pablo", "Javier", "Sergio", "Alvaro", "Diego", "Daniel", "Adrian", "Hugo", "Raul", "Carlos"],
        ["Garcia", "Fernandez", "Gonzalez", "Rodriguez", "Lopez", "Martinez", "Sanchez", "Perez", "Alonso", "Menendez"],
    ),
    "Nemacka": (
        ["Lukas", "Jonas", "Felix", "Leon", "Maximilian", "Paul", "Tobias", "Jan", "Niklas", "Florian"],
        ["Muller", "Schmidt", "Schneider", "Fischer", "Weber", "Meyer", "Wagner", "Becker", "Hoffmann", "Koch"],
    ),
    "Holandija": (
        ["Daan", "Sem", "Lars", "Bram", "Thijs", "Ruben", "Jesse", "Stijn", "Jasper", "Niels"],
        ["de Jong", "Jansen", "de Vries", "van den Berg", "Bakker", "Visser", "Smit", "Meijer", "Mulder", "de Boer"],
    ),
    "Japan": (
        ["Haruto", "Yuto", "Sota", "Ren", "Kaito", "Daiki", "Takumi", "Kenta", "Shota", "Ryota"],
        ["Sato", "Suzuki", "Takahashi", "Tanaka", "Watanabe", "Ito", "Yamamoto", "Nakamura", "Kobayashi", "Kato"],
    ),
    "Irska": (
        ["Sean", "Conor", "Liam", "Cian", "Darragh", "Niall", "Padraig", "Eoin", "Ciaran", "Ronan"],
        ["Murphy", "Kelly", "O'Sullivan", "Walsh", "Byrne", "Ryan", "O'Brien", "Doyle", "McCarthy", "Fitzgerald"],
    ),
    "Norveska": (
        ["Ola", "Magnus", "Erik", "Sindre", "Henrik", "Even", "Sondre", "Kristian", "Aksel", "Torbjorn"],
        ["Hansen", "Johansen", "Olsen", "Larsen", "Andersen", "Pedersen", "Nilsen", "Berg", "Haugen", "Johnsen"],
    ),
}

NEW_CLUBS = [
    ("EC Paraty", "PAR", "Brazil", "gold"),
    ("US Alberobello", "ALB", "Italija", "white"),
    ("CD Cudillero", "CUD", "Spanija", "orange"),
    ("SV Bacharach", "BAC", "Nemacka", "maroon"),
    ("VV Giethoorn", "GIE", "Holandija", "sky"),
    ("FC Shirakawa", "SHI", "Japan", "gray"),
    ("Dingle FC", "DIN", "Irska", "black"),
    ("Reine IL", "REI", "Norveska", "purple"),
]

SQUAD_TEMPLATE = {"GK": 2, "DF": 4, "MF": 3, "FW": 3}
SEASON_START = date(2026, 7, 1)


def _rating(rng, strength):
    value = round(rng.gauss(strength, 2))
    return max(1, min(20, value))


def _birth_date(rng):
    age_in_days = rng.randint(18 * 365, 35 * 365)
    return SEASON_START - timedelta(days=age_in_days)


def _new_player(rng, country, position, strength):
    first_names, last_names = NAMES[country]
    return Player(
        first_name=rng.choice(first_names),
        last_name=rng.choice(last_names),
        birth_date=_birth_date(rng),
        position=position,
        rating=_rating(rng, strength),
    )


def create_club(name, short_name, country, color, league, rng):
    club = Club(
        name=name,
        short_name=short_name,
        color=color,
        league=league,
    )
    strength = rng.uniform(8, 15)
    for position, count in SQUAD_TEMPLATE.items():
        for _ in range(count):
            club.players.append(_new_player(rng, country, position, strength))
    return club