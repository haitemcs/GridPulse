from fastapi import FastAPI

from app.api.router import api_router

app = FastAPI(
    title="GridPulse API",
    description="Backend API for intelligent electric fleet and charging management.",
    version="0.1.0",
)

app.include_router(api_router)


@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    """Return a basic service health status."""
    return {"status": "ok", "service": "gridpulse-api"}
