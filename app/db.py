import os

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./gridpulse.db").strip()

# Normalize hosted PostgreSQL URLs to the installed psycopg 3 driver.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)


connect_args = {}

if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    pool_recycle=300,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


# Create missing tables and apply small migrations to existing databases.
def create_tables():
    from app import models

    Base.metadata.create_all(bind=engine)

    # Lightweight migrations for existing databases.
    if DATABASE_URL.startswith("sqlite"):
        user_columns = {column["name"] for column in inspect(engine).get_columns("users")}
        if "is_active" not in user_columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE users ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT 1"))
        columns = {column["name"] for column in inspect(engine).get_columns("stations")}
        with engine.begin() as connection:
            if "latitude" not in columns:
                connection.execute(text("ALTER TABLE stations ADD COLUMN latitude FLOAT"))
            if "longitude" not in columns:
                connection.execute(text("ALTER TABLE stations ADD COLUMN longitude FLOAT"))
            if "is_virtual" not in columns:
                connection.execute(text("ALTER TABLE stations ADD COLUMN is_virtual BOOLEAN NOT NULL DEFAULT 1"))
            if "status" not in columns:
                connection.execute(text("ALTER TABLE stations ADD COLUMN status VARCHAR(24) NOT NULL DEFAULT 'ACTIVE'"))
            if "charger_count" not in columns:
                connection.execute(text("ALTER TABLE stations ADD COLUMN charger_count INTEGER NOT NULL DEFAULT 8"))
            if "available_chargers" not in columns:
                connection.execute(text("ALTER TABLE stations ADD COLUMN available_chargers INTEGER NOT NULL DEFAULT 8"))
            if "charging_power_kw" not in columns:
                connection.execute(text("ALTER TABLE stations ADD COLUMN charging_power_kw FLOAT NOT NULL DEFAULT 150"))
    else:
        user_columns = {column["name"] for column in inspect(engine).get_columns("users")}
        if "is_active" not in user_columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE users ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT TRUE"))
        columns = {column["name"] for column in inspect(engine).get_columns("stations")}
        migrations = {"status": "ALTER TABLE stations ADD COLUMN status VARCHAR(24) NOT NULL DEFAULT 'ACTIVE'", "charger_count": "ALTER TABLE stations ADD COLUMN charger_count INTEGER NOT NULL DEFAULT 8", "available_chargers": "ALTER TABLE stations ADD COLUMN available_chargers INTEGER NOT NULL DEFAULT 8", "charging_power_kw": "ALTER TABLE stations ADD COLUMN charging_power_kw DOUBLE PRECISION NOT NULL DEFAULT 150"}
        with engine.begin() as connection:
            for column, statement in migrations.items():
                if column not in columns:
                    connection.execute(text(statement))
