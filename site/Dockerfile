FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY predictor.py scraper.py pipeline.py teams.py main.py ./
COPY templates ./templates
COPY static ./static

# run as a non-root user
RUN useradd --create-home appuser
USER appuser

# one worker keeps refreshes from running twice; long timeout covers retraining
CMD exec gunicorn --bind :$PORT --workers 1 --threads 4 --timeout 300 main:app
