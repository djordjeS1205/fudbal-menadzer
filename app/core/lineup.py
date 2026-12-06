POSITION_ORDER = ["GK", "DF", "MF", "FW"]

FORMATIONS = {
    "2-1-1": {"DF": 2, "MF": 1, "FW": 1},
    "1-2-1": {"DF": 1, "MF": 2, "FW": 1},
    "1-1-2": {"DF": 1, "MF": 1, "FW": 2},
    "2-2": {"DF": 2, "MF": 0, "FW": 2},
    "3-1": {"DF": 3, "MF": 0, "FW": 1},
}


def best_lineup(players, formation="2-1-1"):
    by_rating = sorted(players, key=lambda p: p.rating, reverse=True)
    lineup = [next(p for p in by_rating if p.position == "GK")]

    for position, count in FORMATIONS[formation].items():
        lineup += [p for p in by_rating if p.position == position][:count]

    for player in by_rating:
        if len(lineup) == 5:
            break
        if player not in lineup and player.position != "GK":
            lineup.append(player)

    return lineup

def validate_lineup(players, formation):
    if formation not in FORMATIONS:
        return "Nepoznata formacija."
    if len(players) != 5 or len(set(players)) != 5:
        return "Sastav mora imati tacno 5 razlicitih igraca."

    counts = {position: 0 for position in POSITION_ORDER}
    for player in players:
        counts[player.position] += 1

    if counts["GK"] != 1:
        return "Sastav mora imati tacno jednog golmana."
    for position, needed in FORMATIONS[formation].items():
        if counts[position] != needed:
            return f"Formacija {formation} trazi {needed} {position}, a izabrano je {counts[position]}."
    return None