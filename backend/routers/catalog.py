"""
routers/catalog.py — Content catalog router for ViralScope API.
"""

from __future__ import annotations

import json
import os
from typing import Any

from fastapi import APIRouter, HTTPException

router = APIRouter(tags=["Catalog"])

_CATALOG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "data", "content_catalog.json"
)


def _load_catalog() -> dict:
    try:
        with open(_CATALOG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise HTTPException(status_code=500, detail="Content catalog file not found.")
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=500, detail=f"Content catalog JSON error: {e}")


@router.get("/catalog")
def get_catalog() -> dict:
    """Return the full content catalog with all categories and scenarios."""
    return _load_catalog()


@router.get("/catalog/{category_id}")
def get_category(category_id: str) -> dict:
    """Return a single content category by ID."""
    catalog = _load_catalog()
    for category in catalog.get("categories", []):
        if category.get("id") == category_id:
            return category
    raise HTTPException(status_code=404, detail=f"Category '{category_id}' not found.")


@router.get("/catalog/{category_id}/{scenario_id}")
def get_scenario(category_id: str, scenario_id: str) -> dict:
    """Return a single content scenario by category and scenario ID."""
    catalog = _load_catalog()
    for category in catalog.get("categories", []):
        if category.get("id") == category_id:
            for scenario in category.get("scenarios", []):
                if scenario.get("id") == scenario_id:
                    scenario_with_category = dict(scenario)
                    scenario_with_category["category"] = category.get("label", category_id)
                    scenario_with_category["category_id"] = category_id
                    return scenario_with_category
            raise HTTPException(
                status_code=404,
                detail=f"Scenario '{scenario_id}' not found in category '{category_id}'.",
            )
    raise HTTPException(status_code=404, detail=f"Category '{category_id}' not found.")
