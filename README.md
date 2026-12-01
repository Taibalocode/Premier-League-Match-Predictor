# Premier-League-Match-Predictor

A machine learning pipeline that predicts Premier League match winners from each team's recent form.

- **Model:** Random Forest classifier (scikit-learn)
- **Data:** 3 seasons (2023/24–2025/26) from FBref, about 2,200 team-matches
- **Features:** 3-match rolling averages of goals for/against, shots, shots on target, penalties and penalty attempts for both teams, plus venue, opponent, kickoff hour and day of week
- **Evaluation:** trained on 2023/24 + 2024/25, tested on the full held-out 2025/26 season

**Result:** 58.9% precision on predicted wins (33 of 56) vs. a 36.2% base win rate.

The notebook is `Scrapping - Copy/MatchPredictor.ipynb`. See the top of the notebook for the Dec 2026 changes (new season, two data bug fixes, and features FBref no longer provides).
