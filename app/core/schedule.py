def round_robin(club_ids):
    teams = list(club_ids)
    if len(teams) % 2:
        teams.append(None)
    n = len(teams)

    first_half = []
    for round_index in range(n - 1):
        pairs = []
        for i in range(n // 2):
            a, b = teams[i], teams[n - 1 - i]
            if a is None or b is None:
                continue
            pairs.append((a, b) if round_index % 2 == 0 else (b, a))
        first_half.append(pairs)
        teams = [teams[0], teams[-1]] + teams[1:-1]

    second_half = [[(away, home) for home, away in pairs] for pairs in first_half]
    return first_half + second_half