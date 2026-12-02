"""Premier League win-probability model.

Data: football-data.co.uk season CSVs (one row per match).
Features per team-match: Elo rating (pre-match) + 5-match rolling form
(goals for/against, shots, shots on target, points, goal difference)
for both teams, plus home/away.
Model: Random Forest with sigmoid-calibrated probabilities.
"""
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import brier_score_loss, precision_score

WINDOW = 5
FORM = ["GF", "GA", "Sh", "SoT", "pts", "GD"]
ROLL = [f"{s}_r{WINDOW}" for s in FORM]
PRED = ["home", "elo_x", "elo_y"] + [f"{r}_x" for r in ROLL] + [f"{r}_y" for r in ROLL]
PICK_THRESHOLD = 0.65


def load_matches(frames):
    """frames: list of (season_label, DataFrame in football-data.co.uk format)."""
    rows = []
    for season, f in frames:
        f = f.dropna(subset=["HomeTeam", "AwayTeam"]).copy()
        f["Date"] = pd.to_datetime(f["Date"], dayfirst=True, errors="coerce")
        f["Season"] = season
        rows.append(f)
    return pd.concat(rows, ignore_index=True).sort_values("Date").reset_index(drop=True)


def _team_rows(m):
    """One row per team per match (home and away perspectives)."""
    played = m.dropna(subset=["FTHG", "FTAG"])
    home = pd.DataFrame({"Date": played.Date, "Season": played.Season, "Team": played.HomeTeam,
                         "Opp": played.AwayTeam, "home": 1, "GF": played.FTHG, "GA": played.FTAG,
                         "Sh": played.HS, "SoT": played.HST})
    away = pd.DataFrame({"Date": played.Date, "Season": played.Season, "Team": played.AwayTeam,
                         "Opp": played.HomeTeam, "home": 0, "GF": played.FTAG, "GA": played.FTHG,
                         "Sh": played.AS, "SoT": played.AST})
    t = pd.concat([home, away], ignore_index=True)
    for c in ["GF", "GA", "Sh", "SoT"]:
        t[c] = pd.to_numeric(t[c], errors="coerce")
    t["pts"] = np.select([t.GF > t.GA, t.GF == t.GA], [3, 1], 0)
    t["GD"] = t.GF - t.GA
    t["target"] = (t.GF > t.GA).astype(int)
    return t.sort_values(["Team", "Date"]).reset_index(drop=True)


def _elo(m):
    """Pre-match Elo for every played match, plus current ratings after the last match."""
    elo, pre = {}, {}
    for r in m.dropna(subset=["FTHG", "FTAG"]).itertuples():
        h, a = r.HomeTeam, r.AwayTeam
        rh, ra = elo.get(h, 1500), elo.get(a, 1500)
        pre[(r.Date, h)], pre[(r.Date, a)] = rh, ra
        expected = 1 / (1 + 10 ** ((ra - rh - 60) / 400))          # 60 = home advantage
        score = 1 if r.FTHG > r.FTAG else 0.5 if r.FTHG == r.FTAG else 0
        k = 20 * np.log1p(abs(r.FTHG - r.FTAG) + 1)               # bigger wins move more
        elo[h], elo[a] = rh + k * (score - expected), ra - k * (score - expected)
    return pre, elo


def build_training_set(m):
    """Feature rows for every played team-match (form uses only earlier games)."""
    t = _team_rows(m)
    pre, _ = _elo(m)
    t["elo"] = [pre.get((d, team), np.nan) for d, team in zip(t.Date, t.Team)]
    t[ROLL] = t.groupby("Team")[FORM].transform(
        lambda s: s.rolling(WINDOW, closed="left", min_periods=WINDOW).mean())
    t = t.dropna(subset=ROLL + ["elo"])
    x = t.merge(t, left_on=["Date", "Opp"], right_on=["Date", "Team"], suffixes=("_x", "_y"))
    x["home"] = x["home_x"]
    x["target"] = x["target_x"]
    x["Season"] = x["Season_x"]
    return x.dropna(subset=PRED)


def current_form(m):
    """Each team's latest rolling form and Elo, for predicting upcoming games."""
    t = _team_rows(m)
    _, elo = _elo(m)
    last = t.groupby("Team").tail(WINDOW).groupby("Team")[FORM].mean()
    counts = t.groupby("Team").size()
    last = last[counts >= WINDOW]
    last.columns = ROLL
    last["elo"] = pd.Series(elo)
    return last


def new_model():
    return CalibratedClassifierCV(
        RandomForestClassifier(n_estimators=300, min_samples_split=10, random_state=1),
        method="sigmoid", cv=5)


def train(train_rows):
    return new_model().fit(train_rows[PRED], train_rows["target"])


def predict_fixtures(model, form, fixtures):
    """Home win / draw / away win probabilities for each upcoming fixture."""
    out = []
    for r in fixtures.itertuples():
        if r.HomeTeam not in form.index or r.AwayTeam not in form.index:
            continue
        h, a = form.loc[r.HomeTeam], form.loc[r.AwayTeam]
        def row(team, opp, home):
            d = {"home": home, "elo_x": team["elo"], "elo_y": opp["elo"]}
            d.update({f"{c}_x": team[c] for c in ROLL})
            d.update({f"{c}_y": opp[c] for c in ROLL})
            return d
        X = pd.DataFrame([row(h, a, 1), row(a, h, 0)])[PRED]
        p_home, p_away = model.predict_proba(X)[:, 1]
        total = p_home + p_away
        if total > 0.95:                       # keep room for a draw; rescale both sides
            p_home, p_away = p_home * 0.95 / total, p_away * 0.95 / total
        out.append({
            "date": r.Date.strftime("%A %-d %B"), "iso": r.Date.strftime("%Y-%m-%d"), "time": str(r.Time), "home": r.HomeTeam, "away": r.AwayTeam,
            "p_home": round(float(p_home), 3), "p_draw": round(float(1 - p_home - p_away), 3),
            "p_away": round(float(p_away), 3),
            "pick": r.HomeTeam if p_home >= PICK_THRESHOLD else r.AwayTeam if p_away >= PICK_THRESHOLD else None,
        })
    return out


def evaluate(train_rows, test_rows):
    """Out-of-sample scores: precision on confident picks and Brier score vs. a base-rate guess."""
    model = train(train_rows)
    p = model.predict_proba(test_rows[PRED])[:, 1]
    picks = (p > PICK_THRESHOLD).astype(int)
    y = test_rows["target"].values
    base = np.full(len(y), train_rows["target"].mean())
    return {
        "matches": int(len(test_rows) // 2),
        "picks": int(picks.sum()),
        "picks_correct": int(y[picks == 1].sum()),
        "precision": float(precision_score(y, picks, zero_division=0)),
        "brier": float(brier_score_loss(y, p)),
        "brier_base": float(brier_score_loss(y, base)),
        "base_win_rate": float(y.mean()),
    }
