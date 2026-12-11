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


def create_tables():
    from app import models

    Base.metadata.create_all(bind=engine)

    # Lightweight SQLite migration for databases created before station mapping.
    if DATABASE_URL.startswith("sqlite"):
        columns = {column["name"] for column in inspect(engine).get_columns("stations")}
        with engine.begin() as connection:
            if "latitude" not in columns:
                connection.execute(text("ALTER TABLE stations ADD COLUMN latitude FLOAT"))
            if "longitude" not in columns:
                connection.execute(text("ALTER TABLE stations ADD COLUMN longitude FLOAT"))
            if "is_virtual" not in columns:
                connection.execute(text("ALTER TABLE stations ADD COLUMN is_virtual BOOLEAN NOT NULL DEFAULT 1"))
