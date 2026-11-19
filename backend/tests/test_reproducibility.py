"""Test deterministic reproducibility for ViralScope simulations."""

from fastapi.testclient import TestClient
from main import app


def test_simulation_reproducibility():
    """Identical request with the same seed must produce byte-identical responses."""
    client = TestClient(app)

    payload = {
        "content_id": "ent_001",
        "profile_id": "platform_neutral",
        "n_nodes": 120,
        "demographic_mode": "india_weighted",
        "diffusion_model": "IC",
        "n_seeds": 5,
        "seed_strategy": "affinity",
        "n_runs": 3,
        "seed": 999,
        "include_node2vec": False,
        "include_extensions": False,
    }

    res1 = client.post("/api/simulations/run", json=payload)
    assert res1.status_code == 200
    data1 = res1.json()

    res2 = client.post("/api/simulations/run", json=payload)
    assert res2.status_code == 200
    data2 = res2.json()

    # Compare key deterministic metrics
    assert data1["virality_result"]["score"] == data2["virality_result"]["score"]
    assert data1["virality_result"]["classification"] == data2["virality_result"]["classification"]
    assert data1["virality_result"]["components"] == data2["virality_result"]["components"]
    assert data1["simulation_summary"]["mean_activated"] == data2["simulation_summary"]["mean_activated"]
    assert data1["best_run"]["total_activated"] == data2["best_run"]["total_activated"]
    assert data1["best_run"]["seed_nodes"] == data2["best_run"]["seed_nodes"]
    assert data1["best_run"]["activated_nodes"] == data2["best_run"]["activated_nodes"]
    assert data1["network_metrics"]["n_edges"] == data2["network_metrics"]["n_edges"]
    assert data1["network_metrics"]["avg_clustering"] == data2["network_metrics"]["avg_clustering"]
