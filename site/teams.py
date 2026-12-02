"""Club colours for the probability bars (primary, secondary)."""

COLOURS = {
    "Arsenal": ("#EF0107", "#063672"),
    "Aston Villa": ("#670E36", "#95BFE5"),
    "Bournemouth": ("#B50E12", "#111111"),
    "Brentford": ("#E30613", "#140E0C"),
    "Brighton": ("#0057B8", "#FFCD00"),
    "Burnley": ("#6C1D45", "#99D6EA"),
    "Chelsea": ("#034694", "#DBA111"),
    "Coventry": ("#59CBE8", "#1A2A47"),
    "Crystal Palace": ("#1B458F", "#C4122E"),
    "Everton": ("#003399", "#F5F5F5"),
    "Fulham": ("#1D1D1B", "#CC0000"),
    "Hull": ("#F5A12D", "#1A1A1A"),
    "Ipswich": ("#3A64A3", "#DE2C37"),
    "Leeds": ("#FFCD00", "#1D428A"),
    "Leicester": ("#003090", "#FDBE11"),
    "Liverpool": ("#C8102E", "#00B2A9"),
    "Luton": ("#F78F1E", "#002D62"),
    "Man City": ("#6CABDD", "#1C2C5B"),
    "Man United": ("#DA291C", "#FBE122"),
    "Middlesbrough": ("#E11B22", "#1A1A1A"),
    "Newcastle": ("#241F20", "#41B6E6"),
    "Norwich": ("#00A650", "#FFF200"),
    "Nott'm Forest": ("#DD0000", "#1A1A1A"),
    "Sheffield United": ("#EE2737", "#0D171A"),
    "Southampton": ("#D71920", "#130C0E"),
    "Sunderland": ("#EB172B", "#211E1E"),
    "Tottenham": ("#132257", "#B8BCC4"),
    "West Brom": ("#122F67", "#F5F5F5"),
    "West Ham": ("#7A263A", "#1BB1E7"),
    "Wolves": ("#FDB913", "#231F20"),
}
FALLBACK = ("#2F3B52", "#8A94A6")


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _distance(a, b):
    return sum((x - y) ** 2 for x, y in zip(_rgb(a), _rgb(b))) ** 0.5


def text_on(bg):
    """Dark or light text, whichever reads better on this background."""
    r, g, b = (c / 255 for c in _rgb(bg))
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return "#101820" if lum > 0.55 else "#FFFFFF"


def on_dark(colour):
    """Swap very dark club colours for a light grey when shown on the dark hero."""
    r, g, b = (c / 255 for c in _rgb(colour))
    return "#D5DCE1" if 0.2126 * r + 0.7152 * g + 0.0722 * b < 0.2 else colour


def pair(home, away):
    """Bar colours for a fixture; the away side switches to its second colour on a clash."""
    h = COLOURS.get(home, FALLBACK)[0]
    a_primary, a_secondary = COLOURS.get(away, FALLBACK)
    a = a_secondary if _distance(h, a_primary) < 120 else a_primary
    return {"home": h, "home_text": text_on(h), "away": a, "away_text": text_on(a)}
