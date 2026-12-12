FROM python:3.12-slim

WORKDIR /app

# Install dependencies first so this layer is cached when only code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Application code, the static frontend, and the Alembic migrations.
COPY app ./app
COPY frontend ./frontend
COPY alembic.ini ./
COPY migrations ./migrations

EXPOSE 8000

# Apply database migrations, then start the API. If the migration fails, the server does not start.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
