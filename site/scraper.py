"""Downloads Premier League results and upcoming fixtures from football-data.co.uk.

The site publishes one CSV per season (updated a couple of times a week) and a
fixtures.csv with the next round of games across leagues.
"""
import io
from datetime import date

import pandas as pd
import requests

BASE = "https://www.football-data.co.uk"
HEADERS = {"User-Agent": "pl-match-predictor/1.0 (student project)"}
SEASONS_BACK = 3  # past seasons to train on, plus the current one


def season_codes(today=None):
    """e.g. Dec 2026 -> ['2324', '2425', '2526', '2627'] (current season last)."""
    today = today or date.today()
    start = today.year if today.month >= 8 else today.year - 1
    years = range(start - SEASONS_BACK, start + 1)
    return [f"{y % 100:02d}{(y + 1) % 100:02d}" for y in years]


def _get_csv(path):
    r = requests.get(f"{BASE}/{path}", headers=HEADERS, timeout=30)
    r.raise_for_status()
    return pd.read_csv(io.StringIO(r.content.decode("utf-8-sig")), on_bad_lines="skip")


def fetch_seasons(today=None):
    """[(season_code, DataFrame)] for the last few seasons and the current one."""
    frames = []
    for code in season_codes(today):
        try:
            frames.append((code, _get_csv(f"mmz4281/{code}/E0.csv")))
        except requests.HTTPError:
            continue  # current season file may not exist yet in early August
    return frames


def fetch_fixtures(today=None):
    """Upcoming Premier League fixtures (division E0) on or after today."""
    f = _get_csv("fixtures.csv")
    f = f[f["Div"] == "E0"].copy()
    f["Date"] = pd.to_datetime(f["Date"], dayfirst=True, errors="coerce")
    today = pd.Timestamp(today or date.today())
    return f[f["Date"] >= today].sort_values(["Date", "Time"]).reset_index(drop=True)
