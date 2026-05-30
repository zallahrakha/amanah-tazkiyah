# Backend Dockerfile — FastAPI + LangGraph engine for Amanah Tazkiyah.
# Multi-stage build: uv installs deps into a venv, runtime image ships the
# venv + app source + data/ (corpus + mock_data.json).

FROM python:3.12-slim AS builder

# uv for fast deterministic installs.
COPY --from=ghcr.io/astral-sh/uv:0.5.4 /uv /uvx /bin/

WORKDIR /app
COPY pyproject.toml ./
# Resolve and install runtime deps into a venv. We point uv at the
# pyproject directly; the project itself isn't installed editable here
# (we COPY the source in the runtime stage).
RUN uv venv /opt/venv \
 && VIRTUAL_ENV=/opt/venv uv pip install --no-cache \
      "fastapi>=0.115" "uvicorn[standard]>=0.32" \
      "pydantic>=2.9" "pydantic-settings>=2.6" \
      "sqlalchemy[asyncio]>=2.0" "asyncpg>=0.30" "alembic>=1.13" \
      "pgvector>=0.3" "anthropic>=0.39" "langgraph>=0.2" \
      "voyageai>=0.2" "httpx>=0.27" "python-multipart>=0.0.12" \
      "structlog>=24.4"

# ── Runtime ─────────────────────────────────────────────
FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates postgresql-client \
 && rm -rf /var/lib/apt/lists/*

COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /app
COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./alembic.ini
COPY data ./data
COPY scripts ./scripts

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

# Railway sets $PORT; fall back to 8000 for local docker run.
ENV PORT=8000
EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
