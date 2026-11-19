"""
routers/insights.py — AI insights router for ViralScope API.

POST /insights accepts:
  - compact summary_for_insights payload
  - full simulation response dict
  - or {"run_id": "..."} referencing a server-cached run.
"""

from __future__ import annotations

import os
from typing import Any, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from services.gemini_service import GeminiService

router = APIRouter(tags=["Insights"])

_gemini = GeminiService()

# LRU cache for recent simulation runs: run_id -> compact_summary (20 entries)
_RUN_CACHE: dict[str, dict] = {}
_MAX_RUN_CACHE = 20


def cache_run_for_insights(run_id: str, summary: dict) -> None:
    if len(_RUN_CACHE) >= _MAX_RUN_CACHE:
        oldest = next(iter(_RUN_CACHE))
        del _RUN_CACHE[oldest]
    _RUN_CACHE[run_id] = summary


def get_cached_run(run_id: str) -> Optional[dict]:
    return _RUN_CACHE.get(run_id)


# ------------------------------------------------------------------
# Request model
# ------------------------------------------------------------------

class InsightsRequest(BaseModel):
    model_config = {"extra": "ignore"}

    run_id: Optional[str] = Field(None, description="Optional cached simulation run ID")
    content: Optional[dict] = Field(default_factory=dict)
    network_metrics: Optional[dict] = Field(default_factory=dict)
    virality_result: Optional[dict] = Field(default_factory=dict)
    demographic_stats: Optional[dict] = None
    demographic_comparison: Optional[dict] = None
    simulation_summary: Optional[dict] = Field(default_factory=dict)
    summary_for_insights: Optional[dict] = None


# ------------------------------------------------------------------
# Endpoint
# ------------------------------------------------------------------

@router.post("/insights")
def generate_insights(request: InsightsRequest) -> dict:
    """
    Generate narrative insights for a simulation run.
    Uses Gemini if configured, else rich rule-based fallback.
    """
    # 1. Resolve payload
    if request.run_id and request.run_id in _RUN_CACHE:
        payload = _RUN_CACHE[request.run_id]
    elif request.summary_for_insights:
        payload = request.summary_for_insights
    else:
        stats = request.demographic_stats or request.demographic_comparison or {}
        payload = {
            "content": request.content or {},
            "network_metrics": request.network_metrics or {},
            "virality_result": request.virality_result or {},
            "demographic_stats": stats,
            "simulation_summary": request.simulation_summary or {},
        }

    insights = _gemini.generate_simulation_insights(payload)

    return {
        **insights,
        "summary": insights.get("summary", ""),
        "propagation": insights.get("propagation_analysis", ""),
        "propagation_analysis": insights.get("propagation_analysis", ""),
        "demographics": insights.get("age_group_insights", ""),
        "age_group_insights": insights.get("age_group_insights", ""),
        "communities": insights.get("community_insights", ""),
        "community_insights": insights.get("community_insights", ""),
        "sna_concepts": insights.get("sna_concepts", ""),
        "source": insights.get("source", "fallback"),
        "model": insights.get("model", "rule_based_engine"),
        "gemini_available": _gemini.available,
    }


@router.get("/insights/status")
def insights_status() -> dict:
    """Return whether Gemini AI is available for insights generation."""
    return {
        "gemini_available": _gemini.available,
        "source": "gemini" if _gemini.available else "fallback",
        "model": _gemini.model_name,
        "message": (
            f"Google Gemini ({_gemini.model_name}) is configured and active."
            if _gemini.available
            else "Gemini API key not set — using deterministic rule-based analysis."
        ),
    }
