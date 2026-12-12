"""Copy the existing local SQLite GridPulse database into an empty PostgreSQL database.

Usage:
    PowerShell:
      $env:DATABASE_URL = "YOUR_POSTGRES_CONNECTION_STRING"
      $env:SOURCE_DATABASE_URL = "sqlite:///./gridpulse.db"
      python scripts/migrate_sqlite_to_postgres.py
"""
import os

from sqlalchemy import create_engine, inspect, select

from app.db import Base
from app import models  # noqa: F401 - register all ORM tables


def normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def main() -> None:
    source_url = os.getenv("SOURCE_DATABASE_URL", "sqlite:///./gridpulse.db")
    target_url = os.getenv("DATABASE_URL")

    if not target_url:
        raise SystemExit("Set DATABASE_URL to your PostgreSQL connection string.")

    source_engine = create_engine(source_url, connect_args={"check_same_thread": False} if source_url.startswith("sqlite") else {})
    target_engine = create_engine(normalize_database_url(target_url), pool_pre_ping=True)

    expected_tables = set(Base.metadata.tables)
    source_tables = set(inspect(source_engine).get_table_names())
    if not expected_tables.issubset(source_tables):
        missing = sorted(expected_tables - source_tables)
        raise SystemExit("Source database is missing tables: " + ", ".join(missing))

    # The target schema must already exist, created by Alembic (`alembic upgrade head`).
    # Creating tables here would bypass the migration history.
    target_inspector = inspect(target_engine)
    missing_on_target = [t.name for t in Base.metadata.sorted_tables if not target_inspector.has_table(t.name)]
    if missing_on_target:
        raise SystemExit("Run `alembic upgrade head` on the target first. Missing tables: " + ", ".join(missing_on_target))

    for table in Base.metadata.sorted_tables:
        if target_inspector.has_table(table.name):
            with target_engine.connect() as connection:
                count = connection.execute(select(table).limit(1)).first()
            if count is not None:
                raise SystemExit(
                    "Target table '" + table.name + "' is not empty. "
                    "Use a new empty PostgreSQL database to avoid duplicate data."
                )

    copied = {}
    with source_engine.connect() as source, target_engine.begin() as target:
        for table in Base.metadata.sorted_tables:
            rows = source.execute(select(table)).mappings().all()
            if rows:
                target.execute(table.insert(), [dict(row) for row in rows])
            copied[table.name] = len(rows)

    print("SQLite to PostgreSQL migration completed.")
    for table_name, count in copied.items():
        print(f"{table_name}: {count} rows")

    source_engine.dispose()
    target_engine.dispose()


if __name__ == "__main__":
    main()
