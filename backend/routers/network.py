"""
routers/network.py — Network generation router for ViralScope API.
"""

from __future__ import annotations

import json
import os
from typing import Any, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from engines.demographic_engine import DemographicEngine
from engines.network_analysis import NetworkAnalyzer
from engines.network_generator import NetworkGenerator

router = APIRouter(tags=["Network"])

_PROFILES_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "data", "simulation_profiles.json"
)


def _load_profiles() -> list[dict]:
    with open(_PROFILES_PATH, "r", encoding="utf-8") as f:
        return json.load(f).get("profiles", [])


def _get_profile(profile_id: str) -> dict:
    for p in _load_profiles():
        if p["id"] == profile_id:
            return p
    raise HTTPException(status_code=404, detail=f"Profile '{profile_id}' not found.")


def _numpy_safe(obj: Any) -> Any:
    """Recursively convert numpy types to native Python types."""
    import numpy as np
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, dict):
        return {k: _numpy_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_numpy_safe(v) for v in obj]
    return obj


# ------------------------------------------------------------------
# Request / Response models
# ------------------------------------------------------------------

class NetworkGenerateRequest(BaseModel):
    profile_id: str = Field(..., description="Simulation profile ID")
    n_nodes: int = Field(500, ge=50, le=5000, description="Number of nodes")
    demographic_mode: str = Field(
        "india_weighted",
        description="Demographic distribution mode: 'balanced' or 'india_weighted'",
    )
    seed: int = Field(42, description="Random seed for reproducibility")


# ------------------------------------------------------------------
# Endpoints
# ------------------------------------------------------------------

@router.post("/network/generate")
def generate_network(request: NetworkGenerateRequest) -> dict:
    """
    Generate a synthetic social network graph.

    Returns nodes, edges, demographic distribution, and network metrics.
    """
    profile = _get_profile(request.profile_id)

    demo_engine = DemographicEngine()
    generator = NetworkGenerator()
    analyzer = NetworkAnalyzer()

    # Generate demographic distribution
    demographic_data = demo_engine.generate_distribution(
        mode=request.demographic_mode,
        n_nodes=request.n_nodes,
        seed=request.seed,
    )

    # Generate graph
    G = generator.generate(
        profile=profile,
        n_nodes=request.n_nodes,
        seed=request.seed,
        demographic_data=demographic_data,
    )

    # Serialise graph
    graph_data = generator.get_graph_data(G)

    # Compute metrics — trim heavy fields for network-only endpoint
    metrics = analyzer.compute_metrics(G)
    # Exclude communities list (can be large) from lightweight endpoint
    metrics_summary = {k: v for k, v in metrics.items() if k != "communities"}
    metrics_summary["n_communities"] = len(metrics.get("communities", []))

    return _numpy_safe({
        "profile": {
            "id": profile["id"],
            "label": profile["label"],
            "graph_type": profile["graph_type"],
        },
        "graph": {
            "nodes": graph_data["nodes"],
            "edges": graph_data["edges"],
        },
        "demographic_distribution": demographic_data,
        "network_metrics": metrics_summary,
    })
