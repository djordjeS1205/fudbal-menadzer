from app.core.lineup import LineupPlayer, best_lineup, validate_lineup


def get_lineup(club):
    return saved_lineup(club) or best_lineup(club.players)


def saved_lineup(club):
    starters = [LineupPlayer(p, p.lineup_position) for p in club.players if p.lineup_position]
    return starters if len(starters) == 5 else None


def save_lineup(club, formation, lineup, mentality=None):
    error = validate_lineup(lineup, formation)
    if error:
        return error
    for player in club.players:
        player.lineup_position = None
    for entry in lineup:
        entry.player.lineup_position = entry.position
    club.formation = formation
    if mentality:
        club.mentality = mentality
    return None
