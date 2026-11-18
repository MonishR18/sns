"""
main.py — ViralScope FastAPI application entry point.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from routers import catalog, profiles, network, simulations, insights

load_dotenv()

app = FastAPI(
    title="ViralScope API",
    version="1.0.0",
    description=(
        "Backend API for ViralScope — a social network analysis app simulating "
        "content virality on synthetic Indian social networks."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(catalog.router, prefix="/api")
app.include_router(profiles.router, prefix="/api")
app.include_router(network.router, prefix="/api")
app.include_router(simulations.router, prefix="/api")
app.include_router(insights.router, prefix="/api")


@app.get("/api/health")
def health() -> dict:
    """Health check endpoint."""
    return {"status": "ok", "service": "ViralScope API", "version": "1.0.0"}


@app.get("/")
def root() -> dict:
    """Root redirect hint."""
    return {
        "message": "ViralScope API is running.",
        "docs": "/docs",
        "health": "/api/health",
    }
