# Deploying the prediction site to Google Cloud Run

Run these in Terminal from this `site` folder. You need the [gcloud CLI](https://cloud.google.com/sdk/docs/install) and a Google Cloud project with billing on (your Hire Ground project works). Everything here fits in the free tier for a site this size.

## 1. Sign in and pick the project

```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
REGION=us-east1
PROJECT=$(gcloud config get-value project)
```

## 2. Turn on the services

```bash
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com \
  cloudscheduler.googleapis.com secretmanager.googleapis.com storage.googleapis.com
```

## 3. Storage bucket for the predictions

```bash
BUCKET=$PROJECT-pl-predictions
gcloud storage buckets create gs://$BUCKET --location=$REGION --uniform-bucket-level-access
```

## 4. Secret token that protects /refresh

```bash
openssl rand -hex 32 | tr -d '\n' | gcloud secrets create pl-refresh-token --data-file=-
```

## 5. Let the service read the bucket and the secret

```bash
SA=$(gcloud projects describe $PROJECT --format='value(projectNumber)')-compute@developer.gserviceaccount.com
gcloud storage buckets add-iam-policy-binding gs://$BUCKET --member=serviceAccount:$SA --role=roles/storage.objectAdmin
gcloud secrets add-iam-policy-binding pl-refresh-token --member=serviceAccount:$SA --role=roles/secretmanager.secretAccessor
```

## 6. Deploy

```bash
gcloud run deploy pl-predictor --source . --region $REGION --allow-unauthenticated \
  --memory 1Gi --timeout 300 \
  --set-env-vars BUCKET=$BUCKET \
  --set-secrets REFRESH_TOKEN=pl-refresh-token:latest
```

The command prints the site URL when it finishes.

## 7. Schedule the scraper (Mondays and Thursdays, 6am Eastern)

```bash
URL=$(gcloud run services describe pl-predictor --region $REGION --format='value(status.url)')
TOKEN=$(gcloud secrets versions access latest --secret=pl-refresh-token)
gcloud scheduler jobs create http pl-refresh --location $REGION \
  --schedule="0 6 * * 1,4" --time-zone="America/New_York" \
  --uri="$URL/refresh" --http-method=POST --headers="X-Refresh-Token=$TOKEN" \
  --attempt-deadline=300s
```

Run it once now so the site has fresh data:

```bash
gcloud scheduler jobs run pl-refresh --location $REGION
```

## Updating the site later

Change the code, then rerun the `gcloud run deploy` command from step 6.

## Running it on your laptop

```bash
pip install -r requirements.txt
REFRESH_TOKEN=dev python main.py
```

Then open http://localhost:8080. Without `BUCKET` set, predictions are saved to `/tmp/predictions.json`.
