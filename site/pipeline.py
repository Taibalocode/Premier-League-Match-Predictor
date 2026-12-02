"""One refresh: scrape the latest data, retrain, and build everything the site shows."""
from datetime import datetime, timezone

import numpy as np

import predictor as P
import scraper


def run(seasons=None, fixtures=None):
    seasons = seasons if seasons is not None else scraper.fetch_seasons()
    fixtures = fixtures if fixtures is not None else scraper.fetch_fixtures()
    codes = [code for code, _ in seasons]
    current = codes[-1]

    matches = P.load_matches(seasons)
    rows = P.build_training_set(matches)
    past = rows[rows.Season != current]
    live = rows[rows.Season == current]

    # Upcoming games: train on everything played so far.
    model = P.train(rows)
    upcoming = P.predict_fixtures(model, P.current_form(matches), fixtures)

    # Track record this season: a model trained only on earlier seasons, so every
    # prediction below was made without seeing that season's results.
    record, recent = None, []
    if len(live):
        past_model = P.train(past)
        live = live.assign(p=past_model.predict_proba(live[P.PRED])[:, 1])
        home = live[live.home == 1].merge(
            live[live.home == 0][["Date", "Team_x", "p"]],
            left_on=["Date", "Team_y"], right_on=["Date", "Team_x"], suffixes=("", "_away"))
        fav_home = home.p >= home.p_away
        fav_won = np.where(fav_home, home.GF_x > home.GA_x, home.GA_x > home.GF_x)
        base = past.target.mean()
        record = {
            "matches": int(len(home)),
            "favourite_won": int(fav_won.sum()),
            "brier": round(float(np.mean((live.p - live.target) ** 2)), 3),
            "brier_base": round(float(np.mean((base - live.target) ** 2)), 3),
        }
        for r in home.sort_values("Date", ascending=False).head(10).itertuples():
            recent.append({
                "date": r.Date.strftime("%d %b"), "home": r.Team_x, "away": r.Team_y,
                "score": f"{int(r.GF_x)}-{int(r.GA_x)}",
                "p_home": round(float(r.p), 2), "p_away": round(float(r.p_away), 2),
                "favourite_won": bool(r.GF_x > r.GA_x if r.p >= r.p_away else r.GA_x > r.GF_x),
            })

    backtest = P.evaluate(rows[rows.Season.isin(codes[:-2])], rows[rows.Season == codes[-2]]) \
        if len(codes) >= 3 else None

    return {
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "season": f"20{current[:2]}/{current[2:]}",
        "upcoming": upcoming,
        "record": record,
        "recent": recent,
        "backtest": backtest,
        "backtest_season": f"20{codes[-2][:2]}/{codes[-2][2:]}" if len(codes) >= 2 else None,
        "pick_threshold": P.PICK_THRESHOLD,
    }
