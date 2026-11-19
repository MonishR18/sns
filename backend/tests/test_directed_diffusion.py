"""Test directed graph generation and cascade directionality.

API facts (verified):
  DiffusionEngine.run_independent_cascade(G, seed_nodes, propagation_probs, max_rounds, seed)
  DiffusionEngine.compute_propagation_probs(G, content, node_data, base_prob, seed, ...) -> dict[(u,v), float]
  DemographicEngine.generate_distribution(...) returns {"distribution": {age_group: ...}, "weights": ..., "metadata": ...}
"""

import networkx as nx
from engines.network_generator import NetworkGenerator
from engines.diffusion_engine import DiffusionEngine
from engines.demographic_engine import DemographicEngine


def test_content_never_spreads_against_edge_direction():
    """Content must strictly flow along directed edges u -> v (v receives from u)."""
    generator = NetworkGenerator()
    demo_engine = DemographicEngine()
    diffusion = DiffusionEngine()

    demo_data = demo_engine.generate_distribution("balanced", n_nodes=150, seed=42)
    # demo_data["distribution"] contains age-group keys (not "proportions")
    age_keys = list(demo_data["distribution"].keys())

    profile = {
        "id": "follower_centric",
        "graph_type": "barabasi_albert",
        "base_propagation_prob": 0.25,
        "target_r0": 1.15,
        "reciprocity": 0.20,
    }

    G = generator.generate(profile, n_nodes=150, seed=42, demographic_data=demo_data)
    assert isinstance(G, nx.DiGraph), "Generated network must be a directed nx.DiGraph"

    content = {
        "id": "test_content",
        "appeal_factor": 0.7,
        "age_affinity": {k: 0.8 for k in age_keys},
        "interest_tags": ["entertainment"],
    }
    node_data = {int(n): dict(attrs) for n, attrs in G.nodes(data=True)}

    # Build propagation probabilities (required by run_independent_cascade)
    propagation_probs = diffusion.compute_propagation_probs(
        G, content, node_data, base_prob=0.25, seed=42
    )

    run = diffusion.run_independent_cascade(
        G=G,
        seed_nodes=[0, 1, 2],
        propagation_probs=propagation_probs,
        seed=42,
    )

    activated_by = run.get("activated_by", {})
    edges_set = set(G.edges())

    for child, parent in activated_by.items():
        if parent is not None:
            # Directed edge parent -> child must exist in G!
            assert (parent, child) in edges_set, (
                f"Activation violated edge direction: {parent} -> {child} does not exist in graph"
            )


def test_reciprocity_target_calibration():
    """Network reciprocity must be calibrated within +-0.05 of profile target."""
    generator = NetworkGenerator()
    demo_engine = DemographicEngine()

    demo_data = demo_engine.generate_distribution("balanced", n_nodes=300, seed=123)

    for target_recip, profile_id in [
        (0.20, "follower_centric"),
        (0.50, "platform_neutral"),
        (0.80, "repost_centric"),
    ]:
        profile = {
            "id": profile_id,
            "graph_type": "barabasi_albert",
            "base_propagation_prob": 0.2,
            "target_r0": 1.15,
            "reciprocity": target_recip,
        }
        G = generator.generate(profile, n_nodes=300, seed=123, demographic_data=demo_data)
        actual_recip = nx.reciprocity(G)
        diff = abs(actual_recip - target_recip)
        assert diff <= 0.05, f"Profile {profile_id} reciprocity diff {diff:.4f} > 0.05 (target {target_recip}, actual {actual_recip})"
