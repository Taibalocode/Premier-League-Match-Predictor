# Premier-League-Match-Predictor

A machine learning pipeline that predicts Premier League match winners from each team's strength and recent form.

- **Model:** Random Forest classifier (scikit-learn)
- **Data:** 3 seasons (2023/24–2025/26) from FBref, about 2,100 team-matches
- **Features:** an Elo team-strength rating, plus 5-match rolling averages of goals, goals against, shots, shots on target, penalties, points and goal difference for both teams, and home/away
- **Evaluation:** settings chosen on 2024/25, then one final test on the full held-out 2025/26 season

**Result:** 64.7% precision on predicted wins (22 of 34) vs. a 36.4% base win rate. Elo was the most important feature.

**Win probabilities:** every match also gets a calibrated win probability (sigmoid scaling). Brier score on 2025/26: 0.216 vs. 0.232 for a base-rate guess (7% better).

**LIVE:** a live prediction site on Google Cloud Run, with a weekly scraper that pulls new matches and updates each upcoming game's win probabilities.

