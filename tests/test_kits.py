from itertools import product

from app.core.kits import COLORS, DEFAULT_COLOR, match_colors
from app.core.world_generator import NEW_CLUBS


MIN_DISTANCE = 50


def to_lab(color):
    channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.9505
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.089
    fx, fy, fz = [t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116 for t in (x, y, z)]
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def distance(first, second):
    pairs = zip(to_lab(COLORS[first]), to_lab(COLORS[second]))
    return sum((a - b) ** 2 for a, b in pairs) ** 0.5


def test_match_kits_are_always_easy_to_tell_apart():
    for home, away in product(COLORS, COLORS):
        assert distance(*match_colors(home, away)) > MIN_DISTANCE, (home, away)


def test_home_team_always_keeps_its_color():
    for home, away in product(COLORS, COLORS):
        assert match_colors(home, away)[0] == home


def test_away_team_changes_only_when_colors_are_similar():
    assert match_colors("red", "blue") == ("red", "blue")
    assert match_colors("red", "maroon") == ("red", "white")
    assert match_colors("gray", "white") == ("gray", "black")
    assert match_colors("sky", "gray") == ("sky", "black")


def test_generated_clubs_have_different_known_colors():
    colors = [color for _, _, _, color in NEW_CLUBS]
    assert len(set(colors)) == len(colors)
    assert DEFAULT_COLOR in COLORS
    assert set(colors) <= set(COLORS)
