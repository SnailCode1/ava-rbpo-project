FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src/ src/
RUN python -m pip install --no-cache-dir . \
    && useradd --system --user-group --no-create-home app

COPY alembic.ini ./
COPY migrations/ migrations/

USER app
EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && exec uvicorn club_service.main:app --host 0.0.0.0 --port 8000"]
