CLUBS = [
    ("FC Leominster", "LEO", "red"),
    ("AS Rocamadour", "ROC", "blue"),
    ("EC Paraty", "PAR", "gold"),
    ("US Alberobello", "ALB", "white"),
    ("CD Cudillero", "CUD", "orange"),
    ("SV Bacharach", "BAC", "maroon"),
    ("VV Giethoorn", "GIE", "sky"),
    ("FC Shirakawa", "SHI", "gray"),
    ("Dingle FC", "DIN", "black"),
    ("Reine IL", "REI", "purple"),
]

SQUADS = {
    "LEO": {
        "GK": [("Vanja", "Milinkovic-Savic", 14), ("Djordje", "Petrovic", 13)],
        "DF": [("Franco", "Baresi", 19), ("Nemanja", "Vidic", 18), ("Achraf", "Hakimi", 17), ("Tarik", "Muharemovic", 12)],
        "MF": [("Jamal", "Musiala", 16), ("Bruno", "Fernandes", 15), ("Ivan", "Ilic", 11)],
        "FW": [("Lamine", "Yamal", 17), ("Lautaro", "Martinez", 15), ("Rafael", "Leao", 13)],
    },
    "ROC": {
        "GK": [("David", "Raya", 16), ("Guglielmo", "Vicario", 13)],
        "DF": [("Marcos", "Cafu", 18), ("Nico", "Schlotterbeck", 15), ("Luka", "Vuskovic", 13), ("Sead", "Kolasinac", 12)],
        "MF": [("Zinedine", "Zidane", 19), ("Dominik", "Szoboszlai", 15), ("Martin", "Baturina", 12)],
        "FW": [("Vinicius", "Vini Jr", 16), ("Carlos", "Raphinha", 16), ("Julian", "Alvarez", 15)],
    },
    "PAR": {
        "GK": [("Mike", "Maignan", 15), ("Dominik", "Livakovic", 13)],
        "DF": [("Josko", "Gvardiol", 16), ("Gabriel", "Magalhaes", 16), ("Alejandro", "Balde", 13), ("Josip", "Sutalo", 12)],
        "MF": [("Florian", "Wirtz", 15), ("Nicolo", "Barella", 13), ("Petar", "Sucic", 13)],
        "FW": [("Johan", "Cruyff", 19), ("Marco", "van Basten", 18), ("Erling", "Haaland", 17)],
    },
    "ALB": {
        "GK": [("Lev", "Yashin", 19), ("Predrag", "Rajkovic", 12)],
        "DF": [("Alessandro", "Bastoni", 16), ("Dean", "Huijsen", 14), ("Strahinja", "Pavlovic", 13), ("Josip", "Stanisic", 13)],
        "MF": [("Ronaldo", "Ronaldinho", 18), ("Vitor", "Vitinha", 17), ("Frenkie", "de Jong", 15)],
        "FW": [("Kylian", "Mbappe", 17), ("Nico", "Williams", 14), ("Rasmus", "Hojlund", 12)],
    },
    "CUD": {
        "GK": [("Joan", "Garcia", 15), ("Stole", "Dimitrievski", 11)],
        "DF": [("William", "Saliba", 17), ("Virgil", "van Dijk", 16), ("Jonathan", "Tah", 15), ("Nikola", "Milenkovic", 13)],
        "MF": [("Diego", "Maradona", 20), ("Xavier", "Xavi", 18), ("Mario", "Pasalic", 12)],
        "FW": [("Michael", "Olise", 16), ("Benjamin", "Sesko", 14), ("Nikola", "Krstovic", 13)],
    },
    "BAC": {
        "GK": [("Mile", "Svilar", 14), ("Unai", "Simon", 13)],
        "DF": [("Roberto", "Carlos", 18), ("Dayot", "Upamecano", 15), ("Pau", "Cubarsi", 15), ("Jules", "Kounde", 14)],
        "MF": [("Rodrigo", "Rodri", 16), ("Moises", "Caicedo", 15), ("Sasa", "Lukic", 12)],
        "FW": [("Ronaldo", "Nazario", 19), ("Ousmane", "Dembele", 17), ("Ante", "Budimir", 12)],
    },
    "GIE": {
        "GK": [("Jordan", "Pickford", 13), ("Nikola", "Vasilj", 12)],
        "DF": [("Franz", "Beckenbauer", 20), ("Paolo", "Maldini", 19), ("Nuno", "Mendes", 17), ("Denzel", "Dumfries", 13)],
        "MF": [("Jude", "Bellingham", 17), ("Joao", "Neves", 16), ("Hakan", "Calhanoglu", 14)],
        "FW": [("Bukayo", "Saka", 15), ("Marcus", "Thuram", 13), ("Petar", "Musa", 11)],
    },
    "SHI": {
        "GK": [("Gianluigi", "Buffon", 18), ("Gianluigi", "Donnarumma", 17)],
        "DF": [("Jurrien", "Timber", 15), ("Amir", "Rrahmani", 13), ("Marc", "Cucurella", 13), ("Jaka", "Bijol", 12)],
        "MF": [("Federico", "Valverde", 16), ("Scott", "McTominay", 15), ("Mateo", "Kovacic", 13)],
        "FW": [("Lionel", "Messi", 20), ("Khvicha", "Kvaratskhelia", 15), ("Dusan", "Vlahovic", 13)],
    },
    "DIN": {
        "GK": [("Alisson", "Becker", 16), ("Jan", "Oblak", 15)],
        "DF": [("Federico", "Dimarco", 15), ("Marc", "Guehi", 13), ("Gleison", "Bremer", 13), ("Ibrahima", "Konate", 13)],
        "MF": [("Luka", "Modric", 18), ("Declan", "Rice", 17), ("Lazar", "Samardzic", 12)],
        "FW": [("Cristiano", "Ronaldo", 19), ("Harry", "Kane", 17), ("Ermedin", "Demirovic", 12)],
    },
    "REI": {
        "GK": [("Thibaut", "Courtois", 17), ("Gregor", "Kobel", 14)],
        "DF": [("Willian", "Pacho", 16), ("Riccardo", "Calafiori", 13), ("Berat", "Djimsiti", 12), ("Milos", "Veljkovic", 11)],
        "MF": [("Andres", "Iniesta", 18), ("Pedro", "Pedri", 17), ("Joshua", "Kimmich", 15)],
        "FW": [("Edson", "Pele", 20), ("Alexander", "Isak", 15), ("Andrej", "Kramaric", 12)],
    },
}
