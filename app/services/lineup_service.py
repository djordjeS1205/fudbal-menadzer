from app.core.lineup import best_lineup, validate_lineup


def get_lineup(club):
    starters = [p for p in club.players if p.is_starter]
    if len(starters) == 5:
        return starters
    return best_lineup(club.players)


def save_lineup(club, formation, players, mentality=None):
    error = validate_lineup(players, formation)
    if error:
        return error
    for player in club.players:
        player.is_starter = player in players
    club.formation = formation
    if mentality:
        club.mentality = mentality
    return None
