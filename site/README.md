# Prediction site

A Flask app on Google Cloud Run that shows win probabilities for upcoming Premier League games.

- `scraper.py` downloads the last 3 seasons plus the current one, and the upcoming fixtures, from football-data.co.uk
- `predictor.py` builds the features (Elo rating + 5-match rolling form), trains a calibrated Random Forest and predicts each fixture
- `pipeline.py` runs one full refresh and also scores the model's track record this season, using a model trained only on earlier seasons
- `main.py` serves the page, a JSON API at `/api/predictions`, and a token-protected `/refresh` endpoint that Cloud Scheduler calls twice a week

Predictions are stored in a Cloud Storage bucket. The refresh token lives in Secret Manager and is checked with a constant-time comparison. The container runs as a non-root user and the app sends basic security headers.

See `DEPLOY.md` to deploy it.
https://pl-predictor-544553502625.us-east1.run.app
