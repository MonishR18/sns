"""API contract validation tests using FastAPI TestClient."""

from fastapi.testclient import TestClient
from main import app
from services.gemini_service import GeminiService


def test_api_health_catalog_profiles():
    client = TestClient(app)

    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"

    r_cat = client.get("/api/catalog")
    assert r_cat.status_code == 200
    categories = r_cat.json().get("categories", [])
    assert len(categories) == 7

    r_prof = client.get("/api/profiles")
    assert r_prof.status_code == 200
    profiles = r_prof.json().get("profiles", [])
    assert len(profiles) == 5


def test_two_step_workflow_and_export():
    client = TestClient(app)

    # 1. Generate Network
    gen_payload = {
        "profile_id": "platform_neutral",
        "n_nodes": 80,
        "demographic_mode": "india_weighted",
        "seed": 42,
    }
    r_gen = client.post("/api/network/generate", json=gen_payload)
    assert r_gen.status_code == 200
    gen_data = r_gen.json()
    assert "network_id" in gen_data
    assert "network_metrics" in gen_data
    net_id = gen_data["network_id"]

    # 2. Run simulation with network_id
    run_payload = {
        "content_id": "ent_001",
        "profile_id": "platform_neutral",
        "n_nodes": 80,
        "demographic_mode": "india_weighted",
        "diffusion_model": "IC",
        "n_seeds": 5,
        "seed_strategy": "affinity",
        "n_runs": 2,
        "seed": 42,
        "network_id": net_id,
        "include_extensions": True,
    }
    r_run = client.post("/api/simulations/run", json=run_payload)
    assert r_run.status_code == 200
    run_data = r_run.json()

    # Canonical response schema check
    required_keys = [
        "request", "content", "profile", "network_data", "network_metrics",
        "top_influencers", "simulation_summary", "propagation_history",
        "best_run", "virality_result", "scoring_config", "demographic_comparison",
        "node2vec_data", "run_id"
    ]
    for k in required_keys:
        assert k in run_data, f"Missing required canonical key: {k}"

    run_id = run_data["run_id"]

    # 3. Test Export endpoints
    r_exp_json = client.get(f"/api/runs/{run_id}/export?format=json")
    assert r_exp_json.status_code == 200
    assert "application/json" in r_exp_json.headers["content-type"]

    r_exp_csv = client.get(f"/api/runs/{run_id}/export?format=csv")
    assert r_exp_csv.status_code == 200
    assert "text/csv" in r_exp_csv.headers["content-type"]
    assert "node_id,age_group" in r_exp_csv.text


def test_gemini_insights_rule_based_fallback():
    """Insights must return reliable fallback analysis when no key is present."""
    client = TestClient(app)

    summary_payload = {
        "content": {"id": "ent_001", "topic": "Cinema", "appeal_factor": 0.8},
        "profile": {"id": "repost_centric", "label": "Repost Centric"},
        "network_metrics": {"n_nodes": 500, "n_communities": 6},
        "virality_result": {
            "score": 68.5,
            "classification": "High",
            "components": {"reach": 0.5, "velocity": 0.8, "community_coverage": 0.7, "cascade_depth": 0.6},
        },
        "simulation_summary": {"model": "IC", "mean_activated": 250},
    }

    res = client.post("/api/insights", json=summary_payload)
    assert res.status_code == 200
    data = res.json()
    assert "summary" in data
    assert "propagation_analysis" in data
    assert "source" in data


def test_numeric_guard_unit_test():
    """Numeric guard must reject fabricated numbers not present in payload."""
    svc = GeminiService()
    payload = {"virality_result": {"score": 68.5}}
    # Text claiming non-existent 99.9/100 score
    suspicious_text = "The cascade achieved a score of 99.9/100 points, which is unprecedented."
    guarded = svc._apply_numeric_guard(suspicious_text, payload, fallback_text="Fallback safe description")
    assert guarded == "Fallback safe description"
