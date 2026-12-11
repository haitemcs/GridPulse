from fastapi import FastAPI

from app.api.routes import router
from app.db import create_tables

app = FastAPI(
    title="GridPulse API",
    description="Backend API for intelligent electric fleet and charging management.",
    version="1.0.0",
)


@app.on_event("startup")
def startup() -> None:
    create_tables()


app.include_router(router)


@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "gridpulse-api"}
