"""Flask app for Cloud Run.

GET  /                 predictions page
GET  /api/predictions  the same data as JSON
POST /refresh          scrape + retrain (called by Cloud Scheduler; needs X-Refresh-Token)
GET  /healthz          health check
"""
import hmac
import json
import logging
import os
import threading
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request

import pipeline
import teams

app = Flask(__name__)
app.jinja_env.globals["colours"] = teams.pair
app.jinja_env.globals["on_dark"] = teams.on_dark
logging.basicConfig(level=logging.INFO)

BUCKET = os.environ.get("BUCKET")                  # GCS bucket for predictions.json (prod)
REFRESH_TOKEN = os.environ.get("REFRESH_TOKEN", "")  # injected from Secret Manager
LOCAL_FILE = Path(os.environ.get("DATA_DIR", "/tmp")) / "predictions.json"
BLOB = "predictions.json"
_lock = threading.Lock()


def _blob():
    from google.cloud import storage
    return storage.Client().bucket(BUCKET).blob(BLOB)


def save(data):
    text = json.dumps(data)
    if BUCKET:
        _blob().upload_from_string(text, content_type="application/json")
    else:
        LOCAL_FILE.write_text(text)


def load():
    try:
        if BUCKET:
            blob = _blob()
            return json.loads(blob.download_as_text()) if blob.exists() else None
        return json.loads(LOCAL_FILE.read_text()) if LOCAL_FILE.exists() else None
    except Exception:
        logging.exception("could not load predictions")
        return None


def refresh():
    with _lock:
        data = pipeline.run()
        save(data)
        logging.info("refreshed: %d upcoming fixtures", len(data["upcoming"]))
        return data


@app.get("/")
def index():
    data = load() or refresh()     # first visit ever builds the predictions
    days = []                      # fixtures grouped by day, in kickoff order
    for m in data["upcoming"]:
        if not days or days[-1][0] != m["date"]:
            days.append((m["date"], []))
        days[-1][1].append(m)
    headline = max(data["upcoming"], key=lambda m: max(m["p_home"], m["p_away"]), default=None)
    return render_template("index.html", d=data, days=days, headline=headline)


@app.get("/api/predictions")
def api():
    return jsonify(load() or refresh())


@app.post("/refresh")
def refresh_endpoint():
    sent = request.headers.get("X-Refresh-Token", "")
    if not REFRESH_TOKEN or not hmac.compare_digest(sent, REFRESH_TOKEN):
        abort(403)
    data = refresh()
    return jsonify({"ok": True, "updated": data["updated"], "fixtures": len(data["upcoming"])})


@app.get("/healthz")
def healthz():
    return "ok"


@app.after_request
def security_headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'")
    return resp


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
