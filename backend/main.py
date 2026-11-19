"""
main.py — ViralScope FastAPI application entry point.
"""

import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from routers import catalog, profiles, network, simulations, insights, analytics, syllabus

load_dotenv()

app = FastAPI(
    title="ViralScope API",
    version="1.0.0",
    description=(
        "Backend API for ViralScope — a social network analysis app simulating "
        "content virality on synthetic Indian social networks."
    ),
)

# Phase 10: Tightened CORS with ALLOWED_ORIGINS env var
allowed_origins_raw = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://localhost:4173",
)
allowed_origins = [o.strip() for o in allowed_origins_raw.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins if allowed_origins else ["*"],
    allow_credentials=True if allowed_origins and "*" not in allowed_origins else False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(catalog.router, prefix="/api")
app.include_router(profiles.router, prefix="/api")
app.include_router(network.router, prefix="/api")
app.include_router(simulations.router, prefix="/api")
app.include_router(insights.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(syllabus.router, prefix="/api")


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
