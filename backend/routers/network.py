"""
routers/network.py — Network generation router for ViralScope API.

POST /network/generate generates a synthetic network graph, computes metrics,
samples if necessary, assigns a network_id, and caches it for the simulation step.
"""

from __future__ import annotations

import hashlib
import json
import os
import random as _random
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

# In-memory graph cache: network_id / cache_key → {G, node_data, metrics, pagerank, demographic_data, profile}
_NETWORK_CACHE: dict[str, dict] = {}
_MAX_CACHE_SIZE = 40


def get_cached_network(id_or_key: str) -> Optional[dict]:
    return _NETWORK_CACHE.get(id_or_key)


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
    graph_model_override: Optional[str] = Field(
        None,
        description="Optional graph model override: 'barabasi_albert' | 'watts_strogatz' | 'erdos_renyi' | 'community'",
    )


# ------------------------------------------------------------------
# Endpoints
# ------------------------------------------------------------------

@router.post("/network/generate")
def generate_network(request: NetworkGenerateRequest) -> dict:
    """
    Generate a synthetic social network graph.

    Returns network_id, network_data (nodes, edges, sampled, sampling_info),
    network_metrics, top_influencers, and demographic distribution.
    Caches the graph in-memory for immediate use in /simulations/run.
    """
    profile = _get_profile(request.profile_id)
    if request.graph_model_override:
        profile = dict(profile)
        profile["graph_type"] = request.graph_model_override

    # Deterministic network_id
    cache_key = f"{profile['id']}_{request.graph_model_override}_{request.n_nodes}_{request.demographic_mode}_{request.seed}"
    net_id = f"net_{hashlib.md5(cache_key.encode()).hexdigest()[:12]}"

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
        graph_model_override=request.graph_model_override,
    )

    graph_data = generator.get_graph_data(G)
    node_data = {int(nid): dict(attrs) for nid, attrs in G.nodes(data=True)}

    # Compute metrics
    metrics = analyzer.compute_metrics(G, seed=request.seed)
    pagerank = metrics.pop("pagerank", {})
    top_influencers = analyzer.get_influential_nodes(G, pagerank, top_n=10)

    # Cache graph for subsequent simulation runs
    if len(_NETWORK_CACHE) >= _MAX_CACHE_SIZE:
        oldest_key = next(iter(_NETWORK_CACHE))
        del _NETWORK_CACHE[oldest_key]

    cached_obj = {
        "network_id": net_id,
        "G": G,
        "node_data": node_data,
        "graph_data": graph_data,
        "metrics": metrics,
        "pagerank": pagerank,
        "demographic_data": demographic_data,
        "profile": profile,
        "top_influencers": top_influencers,
    }
    _NETWORK_CACHE[net_id] = cached_obj
    _NETWORK_CACHE[cache_key] = cached_obj

    # Sampling for visual display (cap 1500)
    cap = 1500
    total_nodes = len(graph_data["nodes"])
    if total_nodes > cap:
        rng = _random.Random(request.seed)
        all_nodes = graph_data["nodes"]
        shown_nodes = rng.sample(all_nodes, cap)
        shown_ids = {n["id"] for n in shown_nodes}
        shown_edges = [
            e for e in graph_data["edges"]
            if e["source"] in shown_ids and e["target"] in shown_ids
        ]
        sampled = True
        sampling_info = {"total_nodes": total_nodes, "shown_nodes": cap}
    else:
        shown_nodes = graph_data["nodes"]
        shown_edges = graph_data["edges"]
        sampled = False
        sampling_info = {"total_nodes": total_nodes, "shown_nodes": total_nodes}

    return _numpy_safe({
        "network_id": net_id,
        "profile": {
            "id": profile["id"],
            "label": profile["label"],
            "graph_type": profile["graph_type"],
            "base_propagation_prob": profile["base_propagation_prob"],
            "target_r0": profile.get("target_r0", 1.0),
        },
        "network_data": {
            "nodes": shown_nodes,
            "edges": shown_edges,
            "sampled": sampled,
            "sampling_info": sampling_info,
        },
        "network_metrics": metrics,
        "top_influencers": top_influencers,
        "demographic_distribution": demographic_data,
    })
