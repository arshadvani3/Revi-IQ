FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# Bake the seeded synthetic dataset into the image so the container is
# self-contained and deterministic on every run.
RUN python -m app.data.generate

# Pre-download the sentence-transformers model at build time so the first
# request doesn't pay the download cost.
RUN python -c "from app.core.item_intelligence import _get_embedding_model; _get_embedding_model()"

EXPOSE 8000

# Shell form (not exec form) so ${PORT} is substituted by the shell: Railway
# and similar platforms inject PORT at runtime and expect the container to
# bind to it. Falls back to 8000 for local docker-compose use, where PORT
# isn't set.
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
