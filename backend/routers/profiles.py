"""
routers/profiles.py — Simulation profiles router for ViralScope API.
"""

from __future__ import annotations

import json
import os

from fastapi import APIRouter, HTTPException

router = APIRouter(tags=["Profiles"])

_PROFILES_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "data", "simulation_profiles.json"
)


def _load_profiles() -> dict:
    try:
        with open(_PROFILES_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise HTTPException(status_code=500, detail="Simulation profiles file not found.")
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=500, detail=f"Simulation profiles JSON error: {e}")


@router.get("/profiles")
def get_profiles() -> dict:
    """Return all simulation profiles."""
    return _load_profiles()


@router.get("/profiles/{profile_id}")
def get_profile(profile_id: str) -> dict:
    """Return a single simulation profile by ID."""
    data = _load_profiles()
    for profile in data.get("profiles", []):
        if profile.get("id") == profile_id:
            return profile
    raise HTTPException(status_code=404, detail=f"Profile '{profile_id}' not found.")
