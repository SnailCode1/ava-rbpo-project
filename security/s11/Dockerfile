FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src/ src/
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir . \
    && useradd --system --user-group --no-create-home app

COPY alembic.ini ./
COPY migrations/ migrations/

USER app
EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && exec uvicorn club_service.main:app --host 0.0.0.0 --port 8000"]
