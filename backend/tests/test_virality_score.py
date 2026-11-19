"""Test virality score calculations, bounds, weights, and classification boundaries.

API facts (verified):
  ViralityScorer(config_path: str = "...") — constructor takes config_path, NOT scoring_config=
  .scoring_config -> dict  (the loaded JSON)
  .compute_virality_score(simulation_result, network_metrics, content, node_data) -> dict
  .compute_virality_across_runs(all_runs, network_metrics, content, node_data) -> dict
  ._classify(score: float) -> str

  network_metrics must contain: n_nodes, n_communities (int), communities (list), diameter
  scoring_config["classification_thresholds"] is a list of {min: float, label: str} dicts
  Actual classification boundaries: Low < 25.0, Medium 25-50, High 50-75, Very High >= 75
"""

import json
import os
from engines.virality_scorer import ViralityScorer

_CONFIG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "data", "scoring_config.json"
)


def test_scoring_weights_sum_to_one():
    """Scoring weights must sum to exactly 1.0."""
    scorer = ViralityScorer()
    weights = scorer.scoring_config.get("weights", {})
    total = sum(weights.values())
    assert abs(total - 1.0) < 1e-6, f"Weights sum to {total}, expected 1.0"


def test_score_bounds_and_classification():
    """Virality score must always be bounded within [0, 100]."""
    scorer = ViralityScorer()

    # Zero propagation case: reach 0, rounds 0
    zero_run = {
        "total_activated": 0,
        "n_rounds": 0,
        "activated_nodes": [],
        "seed_nodes": [],
    }
    network_metrics_zero = {
        "n_nodes": 500,
        "n_communities": 5,
        "communities": [],
        "diameter": 6,
    }
    zero_result = scorer.compute_virality_score(
        simulation_result=zero_run,
        network_metrics=network_metrics_zero,
        content={"appeal_factor": 0.5, "age_affinity": {}},
        node_data={},
    )
    assert 0.0 <= zero_result["score"] <= 100.0
    assert zero_result["components"]["velocity"] == 0.0
    assert zero_result["classification"] == "Low"

    # Non-trivial case: substantial reach across communities
    high_run = {
        "total_activated": 400,
        "n_rounds": 3,
        "activated_nodes": list(range(400)),
        "seed_nodes": [0, 1, 2, 3, 4],
    }
    network_metrics_high = {
        "n_nodes": 500,
        "n_communities": 4,
        "communities": [
            list(range(100)),
            list(range(100, 200)),
            list(range(200, 300)),
            list(range(300, 400)),
        ],
        "diameter": 8,
    }
    high_result = scorer.compute_virality_score(
        simulation_result=high_run,
        network_metrics=network_metrics_high,
        content={"appeal_factor": 0.9, "age_affinity": {}},
        node_data={},
    )
    assert 0.0 <= high_result["score"] <= 100.0
    # Score must be classified (any valid label)
    assert high_result["classification"] in ("Low", "Medium", "High", "Very High")


def test_classification_boundaries():
    """Score boundaries must match THRESHOLDS: Low<25, Medium 25-50, High 50-75, Very High>=75."""
    with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
        config = json.load(f)

    # Config uses "classification_thresholds" (a list of {min, label} dicts), NOT "thresholds"
    thresholds_list = config["classification_thresholds"]
    # Build a lookup: label -> min
    thresholds = {entry["label"]: entry["min"] for entry in thresholds_list}

    assert thresholds["Low"] == 0.0
    assert thresholds["Medium"] == 25.0
    assert thresholds["High"] == 50.0
    assert thresholds["Very High"] == 75.0

    # ViralityScorer takes config_path (str), NOT scoring_config= kwarg
    scorer = ViralityScorer(config_path=_CONFIG_PATH)

    # Boundary assertions (verified against actual _classify output)
    assert scorer._classify(10.0) == "Low"
    assert scorer._classify(24.9) == "Low"
    assert scorer._classify(25.0) == "Medium"
    assert scorer._classify(40.0) == "Medium"
    assert scorer._classify(49.9) == "Medium"
    assert scorer._classify(50.0) == "High"
    assert scorer._classify(65.0) == "High"
    assert scorer._classify(74.9) == "High"
    assert scorer._classify(75.0) == "Very High"
    assert scorer._classify(90.0) == "Very High"
