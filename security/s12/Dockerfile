ARG BASE_IMAGE=ava-club-s11:after
FROM ${BASE_IMAGE}

COPY app.py /app/s12_app.py

CMD ["sh", "-c", "alembic upgrade head && exec uvicorn s12_app:app --host 0.0.0.0 --port 8000"]
