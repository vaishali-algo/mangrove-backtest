FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt requirements-dev.txt pyproject.toml ./
RUN pip install --no-cache-dir -r requirements.txt
# Install dev dependencies if ENVIRONMENT=dev
ARG ENVIRONMENT=prod
RUN if [ "$ENVIRONMENT" = "dev" ]; then pip install --no-cache-dir -r requirements-dev.txt; fi

COPY src/ ./src/
COPY app.py ./
COPY scripts/ ./scripts/
COPY tests/ ./tests/
COPY examples/ ./examples/

RUN mkdir -p logs examples/strategies

ENV FLASK_APP=app.py \
    FLASK_ENV=production \
    FLASK_RUN_PORT=5001 \
    PYTHONPATH=/app/src

EXPOSE 5001

HEALTHCHECK --interval=30s --timeout=30s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:5001/health || exit 1

CMD ["python", "app.py"]

