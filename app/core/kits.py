COLORS = {
    "red": "#DC2626",
    "blue": "#1D4ED8",
    "white": "#FFFFFF",
    "black": "#111827",
    "orange": "#F97316",
    "purple": "#7C3AED",
    "sky": "#38BDF8",
    "gold": "#EAB308",
    "maroon": "#7F1D1D",
    "gray": "#9CA3AF",
}

DEFAULT_COLOR = "white"

SIMILAR_COLORS = {
    frozenset(("red", "maroon")),
    frozenset(("red", "orange")),
    frozenset(("orange", "gold")),
    frozenset(("blue", "purple")),
    frozenset(("white", "gray")),
    frozenset(("sky", "gray")),
}

LIGHT_COLORS = ("white", "gray", "sky")


def colors_clash(first, second):
    return first == second or frozenset((first, second)) in SIMILAR_COLORS


def match_colors(home, away):
    if not colors_clash(home, away):
        return home, away
    return home, "black" if home in LIGHT_COLORS else "white"
