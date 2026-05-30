FROM python:3.12-slim

WORKDIR /app
COPY backend /app/backend

ENV ATM_HOST=0.0.0.0
ENV ATM_DB_PATH=/data/atm.sqlite3

RUN mkdir -p /data
EXPOSE 10000

CMD ["sh", "-c", "ATM_PORT=${PORT:-8787} python -m backend.app"]
