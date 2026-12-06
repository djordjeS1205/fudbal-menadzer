FORMATION = {"DF": 2, "MF": 1, "FW": 1}


def best_lineup(players, formation=FORMATION):
    by_rating = sorted(players, key=lambda p: p.rating, reverse=True)
    lineup = [next(p for p in by_rating if p.position == "GK")]

    for position, count in formation.items():
        lineup += [p for p in by_rating if p.position == position][:count]

    for player in by_rating:
        if len(lineup) == 5:
            break
        if player not in lineup and player.position != "GK":
            lineup.append(player)

    return lineup